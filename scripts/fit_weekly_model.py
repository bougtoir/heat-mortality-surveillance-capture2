"""Weekly state all-cause quasi-Poisson model, MODEL-BASED ATTRIBUTABLE MORTALITY, capture
metrics, sensitivity analyses and mechanical gate (protocol §6-§12, frozen in commit bd1724654).
Outputs: output/tables/model_*.csv, output/tables/capture_metrics.csv, output/qc/gate_criteria.json"""
import hashlib, json, os, sys
import numpy as np, pandas as pd, statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)


def release_memory():
    """Return freed fit buffers to the OS so the 11 sequential fits fit in ~8 GB of RAM."""
    import ctypes, gc
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        pass


def processed(name):
    """Private full table if present, else the disclosure-controlled public table (*_public.csv)."""
    f = P("data", "processed", name)
    return f if os.path.exists(f) else f.replace(".csv", "_public.csv")
PRIMARY_YEARS = [2018, 2019, 2022, 2023, 2024]
NDRAW = 1000
RNG = np.random.default_rng(20261206)
REGION = {**{s: "Northeast" for s in "09 23 25 33 44 50 34 36 42".split()},
          **{s: "Midwest" for s in "17 18 26 39 55 19 20 27 29 31 38 46".split()},
          **{s: "South" for s in "10 11 12 13 24 37 45 51 54 01 21 28 47 05 22 40 48".split()},
          **{s: "West" for s in "04 08 16 30 32 35 49 56 06 41 53".split()}}


def ns_basis(x, knots, lo=0.0, hi=100.0):
    """Natural cubic spline basis (ESL eq. 5.4-5.5), linear beyond boundary knots; no intercept."""
    k = np.r_[lo, sorted(knots), hi]; K = len(k)
    x = np.asarray(x, float)
    d = lambda j: (np.clip(x - k[j], 0, None) ** 3 - np.clip(x - k[K - 1], 0, None) ** 3) / (k[K - 1] - k[j])
    cols = [x] + [d(j) - d(K - 2) for j in range(K - 2)]
    return np.column_stack(cols)


def load():
    ex = pd.read_csv(P("data", "processed", "state_week_tmean.csv"), dtype={"state_fips": str})
    ex = ex.sort_values(["state_fips", "week_ending"])
    ref = ex[ex.mmwr_year.between(2018, 2024)]
    def pct(g):
        r = ref[ref.state_fips == g.name].tmean_c.values
        return pd.Series(100 * np.searchsorted(np.sort(r), g.tmean_c.values, side="right") / len(r), index=g.index)
    ex["pct"] = ex.groupby("state_fips", group_keys=False).apply(pct).clip(0, 100)
    for L in (1, 2):
        ex[f"pct_l{L}"] = ex.groupby("state_fips").pct.shift(L)
        ex[f"t_l{L}"] = ex.groupby("state_fips").tmean_c.shift(L)
    ex["pct_l0"] = ex.pct
    pcut = {s: {q: float(np.percentile(ref[ref.state_fips == s].tmean_c, q)) for q in (75, 90, 97.5, 99)} for s in ref.state_fips.unique()}
    mo = pd.read_csv(processed("weekly_allcause_state.csv"), dtype={"state_fips": str})
    df = mo.merge(ex, on=["state_fips", "mmwr_year", "mmwr_week"], how="inner")
    return df, pcut


def design(df, nharm, knots, lags):
    woy = 2 * np.pi * df.mmwr_week.values / 52.18
    X = [pd.get_dummies(df.state_fips + "_" + df.mmwr_year.astype(str), dtype=float).values]
    S = pd.get_dummies(df.state_fips, dtype=float).values
    for h in range(1, nharm + 1):
        X += [S * np.sin(h * woy)[:, None], S * np.cos(h * woy)[:, None]]
    B = [ns_basis(df[f"pct_l{L}"].values, knots) for L in lags]
    return np.hstack(X), B


def fit(df, nharm=3, knots=(10, 50, 90), lags=(0, 1), outcome="deaths", pref_fixed=None, label="primary"):
    d = df.dropna(subset=[outcome] + [f"pct_l{L}" for L in lags]).reset_index(drop=True)
    X0, B = design(d, nharm, knots, lags)
    X = np.hstack([X0] + B)
    y = d[outcome].values.astype(float)
    m = sm.GLM(y, X, family=sm.families.Poisson()).fit(scale="X2", maxiter=200)
    nb = B[0].shape[1]; tail = slice(X.shape[1] - nb * len(lags), X.shape[1])
    beta, V = m.params[tail], m.cov_params()[tail, tail]
    grid = np.arange(25, 96)
    curve = lambda b, p: sum(ns_basis(p, knots) @ b[i * nb:(i + 1) * nb] for i in range(len(lags)))
    pref = float(pref_fixed) if pref_fixed is not None else float(grid[np.argmin(curve(beta, grid.astype(float)))])
    # RR at P99 vs Pref (overall), delta method
    g = np.hstack([ns_basis([99.0], knots) - ns_basis([pref], knots)] * len(lags))[0]
    lrr, se = g @ beta, np.sqrt(g @ V @ g)
    M = [(ns_basis(d[f"pct_l{L}"].values, knots) - ns_basis([pref], knots)) * (d[f"pct_l{L}"].values > pref)[:, None] for L in lags]
    def an_mat(bs):  # bs: k x (nb*len(lags)) -> n x k attributable deaths
        tot = sum(M[i] @ bs[:, i * nb:(i + 1) * nb].T for i in range(len(lags)))
        return y[:, None] * (1 - np.exp(-tot))
    a0 = an_mat(beta[None, :])[:, 0]
    draws = RNG.multivariate_normal(beta, V, NDRAW)
    groups = {yv: d.mmwr_year.values == yv for yv in sorted(d.mmwr_year.unique())}
    groups["pooled"] = np.ones(len(d), bool)
    rg = d.state_fips.map(REGION).values
    for r in ("Northeast", "Midwest", "South", "West"):
        groups["region_" + r] = rg == r
    G = np.array([g for g in groups.values()], float)
    S = np.hstack([G @ an_mat(draws[i:i + 100]) for i in range(0, NDRAW, 100)])  # groups x NDRAW
    yrs = [k for k in groups if not isinstance(k, str)]
    summ = {}
    for j, k in enumerate(groups):
        summ[k] = {"est": float(G[j] @ a0), "lo": float(np.percentile(S[j], 2.5)), "hi": float(np.percentile(S[j], 97.5)), "draws": S[j]}
    by_year = {k: v for k, v in summ.items() if not (isinstance(k, str) and k.startswith("region_"))}
    reg = {k[7:]: {kk: v[kk] for kk in ("est", "lo", "hi")} for k, v in summ.items() if isinstance(k, str) and k.startswith("region_")}
    return {"label": label, "n": len(d), "converged": bool(m.converged), "dispersion": float(m.scale),
            "pref": pref, "rr_p99": float(np.exp(lrr)), "rr_p99_lo": float(np.exp(lrr - 1.96 * se)),
            "rr_p99_hi": float(np.exp(lrr + 1.96 * se)), "years": [int(v) for v in yrs], "an": by_year, "an_region_pooledmodel": reg,
            "curve": {int(p): float(np.exp(curve(beta, np.array([float(p)]))[0] - curve(beta, np.array([pref]))[0])) for p in range(0, 101)}}


def coded():
    h = pd.read_csv(processed("heat_coded_mortality.csv"), dtype=str)
    h = h[(h.stratifier == "mmwr_year") & (h.geography == "CONUS")]
    out = {}
    for _, r in h.iterrows():
        out.setdefault(r.construct, {})[int(r.mmwr_year)] = None if r.suppressed == "True" else int(float(r.deaths))
    return out


def metrics(res, cod):
    rows = []
    for yv, a in res["an"].items():
        yrs = res["years"] if yv == "pooled" else [yv]
        c1 = [cod["C1_underlying"].get(int(v)) for v in yrs]; c2 = [cod["C2_any_mention"].get(int(v)) for v in yrs]
        if any(v is None for v in c1 + c2):
            rows.append({"spec": res["label"], "unit": yv, "note": "coded count suppressed/missing"}); continue
        C1, C2, s = sum(c1), sum(c2), a["draws"]
        q = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
        cf = C2 / s; ef = C1 / s; gap = s - C2
        rows.append({"spec": res["label"], "unit": yv, "C1_underlying": C1, "C2_any_mention": C2,
                     "C3_model_based_attributable": a["est"], "C3_lo": a["lo"], "C3_hi": a["hi"],
                     "explicit_coding_fraction": C1 / a["est"], "ecf_lo": q(ef)[0], "ecf_hi": q(ef)[1],
                     "surveillance_capture_fraction": C2 / a["est"], "scf_lo": q(cf)[0], "scf_hi": q(cf)[1],
                     "coding_expansion": C2 / C1, "capture_gap": a["est"] - C2, "gap_lo": q(gap)[0], "gap_hi": q(gap)[1]})
    return rows


# The released run was done in two processes: the first fitted primary..S4_harm4, the second
# loaded those from output/cache and fitted S5..S9, so RNG restarted at the seed for S5.
# `--stop-after S4_harm4` followed by a second call reproduces that sequence (see Makefile).
STOP_AFTER = sys.argv[sys.argv.index("--stop-after") + 1] if "--stop-after" in sys.argv else None


def main():
    df, pcut = load()
    prim = df[df.mmwr_year.isin(PRIMARY_YEARS)]
    has_u071 = "u071_deaths" in df  # state-week U07.1 counts are not in the public release
    if has_u071:
        df["deaths_noncovid"] = df.deaths - df.u071_deaths
    specs = [("primary", prim, {}),
             ("S1_lag0", prim, {"lags": (0,)}), ("S2_lag0_2", prim, {"lags": (0, 1, 2)}),
             ("S3_knots_25_50_75", prim, {"knots": (25, 50, 75)}),
             ("S4_harm2", prim, {"nharm": 2}), ("S4_harm4", prim, {"nharm": 4}),
             ("S5_pref75", prim, {"pref_fixed": 75}), ("S6_pref90", prim, {"pref_fixed": 90}),
             ("S7_allyears_noncovid", df.assign(deaths_noncovid=np.where(df.mmwr_year < 2020, df.deaths, df.deaths_noncovid)) if has_u071 else None, {"outcome": "deaths_noncovid"}),
             ("S8_2018_2019", df[df.mmwr_year.isin([2018, 2019])], {}),
             ("S9_excl2022", df[df.mmwr_year.isin([2018, 2019, 2023, 2024])], {})]
    cod = coded(); results, mrows = {}, []
    import pickle
    cdir = P("output", "cache"); os.makedirs(cdir, exist_ok=True)
    for lab, d, kw in specs:
        if d is None:  # advance RNG exactly as fit() would (multivariate_normal draws NDRAW x dim normals)
            RNG.standard_normal((NDRAW, (len(kw.get("knots", (10, 50, 90))) + 1) * len(kw.get("lags", (0, 1)))))
            print(lab, "skipped: input not in this release", flush=True); continue
        cp = os.path.join(cdir, f"{lab}.pkl")
        key = hashlib.sha256(pd.util.hash_pandas_object(d, index=False).values.tobytes() + repr(sorted(kw.items())).encode()).hexdigest()
        kp = cp[:-4] + ".input_sha256"  # a cached fit is reused only for identical model input
        if os.path.exists(cp) and os.path.exists(kp) and open(kp).read() == key:
            r = pickle.load(open(cp, "rb"))
        else:
            r = fit(d, label=lab, **kw); pickle.dump(r, open(cp, "wb")); open(kp, "w").write(key)
            release_memory()
        results[lab] = r; mrows += metrics(r, cod)
        print(lab, r["n"], "Pref", r["pref"], "RR99 %.3f (%.3f-%.3f)" % (r["rr_p99"], r["rr_p99_lo"], r["rr_p99_hi"]),
              "C3 pooled %.0f (%.0f-%.0f)" % (r["an"]["pooled"]["est"], r["an"]["pooled"]["lo"], r["an"]["pooled"]["hi"]), flush=True)
        if lab == STOP_AFTER:
            print("stopping after", lab, "(rerun to continue from output/cache)"); return
    os.makedirs(P("output", "tables"), exist_ok=True)
    mt = pd.DataFrame(mrows); mt.to_csv(P("output", "tables", "capture_metrics.csv"), index=False)
    summ = [{k: v for k, v in r.items() if k not in ("an", "curve", "an_region_pooledmodel")} | {"C3_pooled": r["an"]["pooled"]["est"], "C3_pooled_lo": r["an"]["pooled"]["lo"], "C3_pooled_hi": r["an"]["pooled"]["hi"]} for r in results.values()]
    pd.DataFrame(summ).to_csv(P("output", "tables", "model_summary.csv"), index=False)
    pd.DataFrame({lab: r["curve"] for lab, r in results.items()}).rename_axis("percentile").to_csv(P("output", "tables", "model_exposure_response.csv"))
    pd.DataFrame([{"spec": "primary", "region": k, **v} for k, v in results["primary"]["an_region_pooledmodel"].items()]).to_csv(P("output", "tables", "model_region_pooledmodel.csv"), index=False)
    # gate
    pr = mt[(mt.spec == "primary") & (mt.unit == "pooled")].iloc[0]
    yr = mt[(mt.spec == "primary") & (mt.unit != "pooled")]
    wq = json.load(open(P("output", "qc", "weekly_allcause_qc.json")))
    w = pd.read_csv(processed("weekly_allcause_state.csv"))
    wprim = w[w.mmwr_year.isin(PRIMARY_YEARS)]
    F = {}
    F["F1"] = bool(yr.C1_underlying.notna().all() and len(yr) == 5 and (yr.C2_any_mention >= yr.C1_underlying).all())
    F["F2"] = bool(1 - wprim.deaths_suppressed.mean() >= 0.99)
    p = results["primary"]
    F["F3"] = bool(p["converged"] and np.isfinite(p["dispersion"]) and p["rr_p99_lo"] > 1)
    F["F4"] = bool(pr.C3_lo > 0)
    F["F5"] = bool(pr.scf_hi < 1)
    F["F6"] = bool(pr.surveillance_capture_fraction <= 0.5)
    key = ["S1_lag0", "S2_lag0_2", "S3_knots_25_50_75", "S4_harm2", "S4_harm4", "S8_2018_2019", "S9_excl2022"]
    kp = mt[(mt.unit == "pooled") & (mt.spec.isin(key + ["primary"]))]
    pos = kp.surveillance_capture_fraction.where(kp.C3_model_based_attributable > 0)
    F["F7"] = bool((kp.C3_lo > 0).all() and (kp.scf_hi < 1).all() and pos.notna().all() and pos.max() / pos.min() <= 2)
    F["F7_detail"] = kp[["spec", "C3_model_based_attributable", "C3_lo", "C3_hi", "surveillance_capture_fraction", "scf_lo", "scf_hi"]].to_dict("records")
    json.dump(F, open(P("output", "qc", "gate_criteria_F1_F7.json"), "w"), indent=1, default=float)
    print({k: v for k, v in F.items() if k != "F7_detail"})


if __name__ == "__main__":
    main()
