"""Parse WONDER heat-coded pages into data/processed/heat_coded_mortality.csv (long format).
Suppressed cells are kept as suppressed (deaths empty); nothing is imputed."""
import glob, json, os, re, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U
ROOT = U.W.ROOT; RAW = os.path.join(ROOT, "data", "raw", "wonder")
FILES = {  # file: (construct, geography, grouping labels)
 "c2_mcd_heat_conus_mmwryear_try2.html": ("C2_any_mention", "CONUS", ["mmwr_year"]),
 "c1_ucd_heat_conus_mmwryear.html": ("C1_underlying", "CONUS", ["mmwr_year"]),
 "c2_mcd_heat_conus_mmwrweek.html": ("C2_any_mention", "CONUS", ["mmwr_week_label"]),
 "c1_ucd_heat_conus_mmwrweek.html": ("C1_underlying", "CONUS", ["mmwr_week_label"]),
 "c2_mcd_heat_state_mmwryear.html": ("C2_any_mention", "state", ["state", "mmwr_year"]),
 "c1_ucd_heat_state_mmwryear.html": ("C1_underlying", "state", ["state", "mmwr_year"]),
 "c2_mcd_heat_conus_year_age10.html": ("C2_any_mention", "CONUS", ["mmwr_year", "age10"]),
 "c1_ucd_heat_conus_year_age10.html": ("C1_underlying", "CONUS", ["mmwr_year", "age10"]),
 "c2_mcd_heat_conus_year_urb2013.html": ("C2_any_mention", "CONUS", ["mmwr_year", "urbanization_2013"]),
 "c1_ucd_heat_conus_year_urb2013.html": ("C1_underlying", "CONUS", ["mmwr_year", "urbanization_2013"]),
 "c2_mcd_heat_conus_year_ucdchapter.html": ("C2_any_mention", "CONUS", ["mmwr_year", "ucd_chapter"]),
}


def main():
    out = []
    for f, (con, geo, labs) in FILES.items():
        p = os.path.join(RAW, f)
        if not os.path.exists(p):
            print("MISSING", f); continue
        for r in U.parse(open(p).read(), len(labs)):
            if any(x.startswith("Total") for x in r[:len(labs)]):
                continue
            d = dict(zip(labs, r[:len(labs)]))
            v = r[len(labs)].replace(",", "")
            out.append({"source_file": f, "construct": con, "geography": geo, "stratifier": "+".join(labs),
                        **d, "deaths": None if v == "Suppressed" else int(v), "suppressed": v == "Suppressed"})
    df = pd.DataFrame(out)
    wk = df.get("mmwr_week_label")
    if wk is not None:
        m = df.mmwr_week_label.fillna("").str.extract(r"(\d{4}) Week (\d+)")
        df.loc[m[0].notna(), "mmwr_year"] = m[0]; df["mmwr_week"] = pd.to_numeric(m[1])
    df.to_csv(os.path.join(ROOT, "data", "processed", "heat_coded_mortality.csv"), index=False)
    print(df.groupby(["source_file"]).agg(n=("deaths", "size"), supp=("suppressed", "sum")))


if __name__ == "__main__":
    main()
