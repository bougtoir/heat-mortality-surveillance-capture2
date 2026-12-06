"""Protocol §11 strata (run only after primary gate GO/STRONG GO) and F8 (region-specific fits).
Each stratum: own model fit (primary specification) on stratum all-cause state-weeks, and own
C1/C2 counts queried with the same filters. Strata whose coded comparison cells are >5%
suppressed are not reported. Suppressed stratum all-cause state-weeks are excluded (not imputed)."""
import glob, json, os, re, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U
import fit_weekly_model as M

RAW = os.path.join(M.ROOT, "data", "raw", "wonder")
REG = {"Census Region 1: Northeast": "Northeast", "Census Region 2: Midwest": "Midwest",
       "Census Region 3: South": "South", "Census Region 4: West": "West"}


def weekly(tag):
    out = []
    for p in sorted(glob.glob(os.path.join(RAW, f"strata_allcause_state_mmwrweek_{tag}_*.html"))):
        for r in U.parse(open(p).read(), 2):
            m = re.match(r"(\d{4}) Week (\d+)", r[1]); st = re.search(r"\((\d\d)\)", r[0])
            if not (m and st):
                continue
            v = r[2].replace(",", "")
            out.append({"state_fips": st.group(1), "mmwr_year": int(m.group(1)), "mmwr_week": int(m.group(2)),
                        "deaths": None if v == "Suppressed" else float(v), "suppressed": v == "Suppressed"})
    return pd.DataFrame(out)


def coded_year(fname, ngroups=1, key=None):
    rows = U.parse(open(os.path.join(RAW, fname)).read(), ngroups)
    out = {}
    for r in rows:
        if any(x.startswith("Total") for x in r[:ngroups]):
            continue
        k = (key(r[0]) if key else None, int(r[ngroups - 1][:4]))
        v = r[ngroups].replace(",", "")
        out[k] = None if v == "Suppressed" else int(v)
    return out


def summarise(lab, res, c1, c2):
    yrs = M.PRIMARY_YEARS
    C1 = [c1.get(y) for y in yrs]; C2 = [c2.get(y) for y in yrs]
    nsup = sum(v is None for v in C1 + C2)
    row = {"stratum": lab, "n_state_weeks": res["n"], "pref": res["pref"], "rr_p99": res["rr_p99"],
           "rr_p99_lo": res["rr_p99_lo"], "rr_p99_hi": res["rr_p99_hi"],
           "C3": res["an"]["pooled"]["est"], "C3_lo": res["an"]["pooled"]["lo"], "C3_hi": res["an"]["pooled"]["hi"],
           "coded_cells_suppressed_frac": nsup / 10}
    if nsup / 10 > 0.05:
        row["note"] = "not reported: >5% suppressed coded cells"; return row
    s = res["an"]["pooled"]["draws"]
    row.update({"C1": sum(C1), "C2": sum(C2), "explicit_coding_fraction": sum(C1) / row["C3"],
                "surveillance_capture_fraction": sum(C2) / row["C3"],
                "scf_lo": float(np.percentile(sum(C2) / s, 2.5)), "scf_hi": float(np.percentile(sum(C2) / s, 97.5)),
                "capture_gap": row["C3"] - sum(C2)})
    return row


def main():
    base, _ = M.load()
    base = base[base.mmwr_year.isin(M.PRIMARY_YEARS)]
    rows, sup = [], {}
    # age strata
    for a in ("agelt65", "agege65"):
        w = weekly(a); sup[a] = float(w.suppressed.mean())
        d = base.drop(columns=["deaths"]).merge(w[["state_fips", "mmwr_year", "mmwr_week", "deaths"]], on=["state_fips", "mmwr_year", "mmwr_week"])
        r = M.fit(d, label=a)
        c1 = {y: v for (_, y), v in coded_year(f"strata_c1_conus_mmwryear_{a}.html").items()}
        c2 = {y: v for (_, y), v in coded_year(f"strata_c2_conus_mmwryear_{a}.html").items()}
        rows.append(summarise(a, r, c1, c2)); print(rows[-1], flush=True)
    # urbanization strata: coded from the 2013-urbanization tables (categories 1-4 / 5-6)
    h = pd.read_csv(os.path.join(M.ROOT, "data", "processed", "heat_coded_mortality.csv"), dtype=str)
    h = h[h.stratifier == "mmwr_year+urbanization_2013"]
    h["grp"] = np.where(h.urbanization_2013.str.contains("Nonmetro"), "nonmetro", "metro")
    for u in ("metro", "nonmetro"):
        w = weekly(u); sup[u] = float(w.suppressed.mean())
        d = base.drop(columns=["deaths"]).merge(w[["state_fips", "mmwr_year", "mmwr_week", "deaths"]], on=["state_fips", "mmwr_year", "mmwr_week"])
        r = M.fit(d, label=u)
        cc = {}
        for con in ("C1_underlying", "C2_any_mention"):
            g = h[(h.construct == con) & (h.grp == u)]
            cc[con] = {int(y): (None if (gg.suppressed == "True").any() else int(pd.to_numeric(gg.deaths).sum())) for y, gg in g.groupby("mmwr_year")}
        rows.append(summarise(u, r, cc["C1_underlying"], cc["C2_any_mention"])); print(rows[-1], flush=True)
    # Census regions (F8): region-specific fits on the full all-cause series
    c1 = coded_year("strata_c1_conus_region_mmwryear.html", 2, key=lambda s: next(v for k, v in REG.items() if k in s))
    c2 = coded_year("strata_c2_conus_region_mmwryear.html", 2, key=lambda s: next(v for k, v in REG.items() if k in s))
    for reg in ("Northeast", "Midwest", "South", "West"):
        d = base[base.state_fips.map(M.REGION) == reg]
        r = M.fit(d, label="region_" + reg)
        rows.append(summarise("region_" + reg, r, {y: v for (k, y), v in c1.items() if k == reg}, {y: v for (k, y), v in c2.items() if k == reg}))
        print(rows[-1], flush=True)
    out = pd.DataFrame(rows); out.to_csv(os.path.join(M.ROOT, "output", "tables", "strata_capture_metrics.csv"), index=False)
    f8 = int((out[out.stratum.str.startswith("region_")].C3_lo > 0).sum())
    json.dump({"F8_regions_with_C3_lo_gt_0": f8, "F8": f8 >= 3, "stratum_allcause_suppressed_frac": sup},
              open(os.path.join(M.ROOT, "output", "qc", "gate_criterion_F8_strata.json"), "w"), indent=1)
    print("F8 regions", f8, sup)


if __name__ == "__main__":
    main()
