"""Parse WONDER all-cause (and U07.1) residence-state x MMWR-week pages into
data/processed/weekly_allcause_state.csv; QC to output/qc/weekly_allcause_qc.json.
Suppressed cells stay 'suppressed' (deaths missing); 'Week Not Available' rows are counted, not used."""
import glob, json, os, re, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U
ROOT = U.W.ROOT; RAW = os.path.join(ROOT, "data", "raw", "wonder")


def rows(pattern, col):
    out, unk = [], []
    for p in sorted(glob.glob(os.path.join(RAW, pattern))):
        for r in U.parse(open(p).read(), 2):
            st = re.search(r"\((\d\d)\)", r[0]).group(1)
            m = re.match(r"(\d{4}) Week (\d+)", r[1])
            val = r[2].replace(",", "")
            if not m:
                unk.append({"file": os.path.basename(p), "state_fips": st, "label": r[1],  # status only, no count
                            col: "0" if val == "0" else "suppressed" if val == "Suppressed" else "10+"}); continue
            out.append({"state_fips": st, "mmwr_year": int(m.group(1)), "mmwr_week": int(m.group(2)),
                        col: None if val == "Suppressed" else int(val), col + "_suppressed": val == "Suppressed"})
    return pd.DataFrame(out), unk


def main():
    a, ua = rows("allcause_conus_state_mmwrweek_*.html", "deaths")
    c, uc = rows("covid_u071_ucd_conus_state_mmwrweek_*.html", "u071_deaths")
    df = a.merge(c, on=["state_fips", "mmwr_year", "mmwr_week"], how="left")
    df.to_csv(os.path.join(ROOT, "data", "processed", "weekly_allcause_state.csv"), index=False)
    qc = {"state_weeks": len(df), "states": df.state_fips.nunique(),
          "weeks_per_year": df.groupby("mmwr_year").mmwr_week.nunique().to_dict(),
          "allcause_suppressed": int(df.deaths_suppressed.sum()),
          "allcause_suppressed_frac": float(df.deaths_suppressed.mean()),
          "allcause_zero": int((df.deaths == 0).sum()),
          "week_not_available_rows": ua,
          "u071_suppressed_by_year": c.groupby("mmwr_year").u071_deaths_suppressed.sum().to_dict() if len(c) else {},
          "min_weekly_deaths": int(df.deaths.min())}
    os.makedirs(os.path.join(ROOT, "output", "qc"), exist_ok=True)
    json.dump(qc, open(os.path.join(ROOT, "output", "qc", "weekly_allcause_qc.json"), "w"), indent=1, default=int)
    print({k: v for k, v in qc.items() if k != "week_not_available_rows"}, "unknown-week rows:", len(ua))


if __name__ == "__main__":
    main()
