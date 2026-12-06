"""Descriptive QC of heat-coded deaths (C1, C2) from data/processed/heat_coded_mortality.csv.
CONUS restriction applied to state rows (WONDER returns AK/HI when grouped by state).
Suppressed cells are never imputed or bounded; the summer share uses shown weekly counts only."""
import os, re
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")
h = pd.read_csv(os.path.join(ROOT, "data", "processed", "heat_coded_mortality.csv"), dtype=str)
h["deaths"] = pd.to_numeric(h.deaths); h["supp"] = h.suppressed == "True"
con = {"C1_underlying": "C1", "C2_any_mention": "C2"}
res = {}
# national (CONUS) by MMWR year
ny = h[h.stratifier == "mmwr_year"].assign(c=lambda d: d.construct.map(con)).pivot(index="mmwr_year", columns="c", values="deaths")
ny["C2_over_C1"] = ny.C2 / ny.C1; ny["contributory_only"] = ny.C2 - ny.C1
ny.to_csv(os.path.join(OUT, "heat_coded_conus_by_year.csv")); res["year"] = ny
# weekly: summer (MMWR weeks 22-39) share of shown counts, and suppression
w = h[h.stratifier == "mmwr_week_label"].copy(); w["mmwr_week"] = pd.to_numeric(w.mmwr_week)
rows = []
for (c, y), g in w.groupby(["construct", "mmwr_year"]):
    tot = ny.loc[y, con[c]]; s = g[g.mmwr_week.between(22, 39)]
    known = s.deaths.sum(); nsup = s.supp.sum(); allsup = g.supp.sum()
    rows.append({"construct": con[c], "mmwr_year": y, "weeks": len(g), "weeks_suppressed": int(allsup),
                 "summer_weeks_suppressed": int(nsup), "summer_known": known,
                 "summer_share_shown": known / tot})
sw = pd.DataFrame(rows); sw.to_csv(os.path.join(OUT, "heat_coded_weekly_summer_concentration.csv"), index=False); res["summer"] = sw
# state-year (CONUS only)
st = h[h.stratifier == "state+mmwr_year"].copy()
st["fips"] = st.state.str.extract(r"\((\d\d)\)")[0]
st = st[~st.fips.isin(["02", "15"]) & st.fips.notna()]
ss = st.groupby("construct").agg(cells=("supp", "size"), suppressed=("supp", "sum"))
ss["suppressed_frac"] = ss.suppressed / ss.cells
ss.to_csv(os.path.join(OUT, "heat_coded_state_year_suppression.csv")); res["state_supp"] = ss
pool = st[st.mmwr_year.isin(["2018", "2019", "2022", "2023", "2024"])]
top = pool[pool.construct == "C2_any_mention"].groupby("state").agg(known=("deaths", "sum"), supp=("supp", "sum")).sort_values("known", ascending=False)
top.to_csv(os.path.join(OUT, "heat_coded_state_C2_primary_years.csv")); res["state_top"] = top.head(8)
# age and urbanization (pooled primary years)
for strat, name in (("mmwr_year+age10", "age10"), ("mmwr_year+urbanization_2013", "urbanization_2013")):
    a = h[(h.stratifier == strat) & h.mmwr_year.isin(["2018", "2019", "2022", "2023", "2024"])]
    a = a[~a[name].fillna("").str.startswith("Total")]
    p = a.groupby([name, "construct"]).agg(known=("deaths", "sum"), supp=("supp", "sum")).unstack()
    p.to_csv(os.path.join(OUT, f"heat_coded_{name}_primary_years.csv")); res[name] = p
# UCD chapter among C2
u = h[h.stratifier == "mmwr_year+ucd_chapter"]
u = u[~u.ucd_chapter.fillna("").str.startswith("Total")]
up = u.groupby("ucd_chapter").agg(known=("deaths", "sum"), supp=("supp", "sum")).sort_values("known", ascending=False)
up.to_csv(os.path.join(OUT, "heat_coded_C2_by_ucd_chapter.csv")); res["ucd"] = up
for k, v in res.items():
    print("==", k); print(v.to_string())
