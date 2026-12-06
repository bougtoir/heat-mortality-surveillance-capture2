"""Public-release disclosure control for WONDER-derived counts.

Rule (CDC WONDER data-use restrictions: suppressed values must not be derivable): within any
table group that has a published total, a suppressed cell must not have a single possible value.
A group with k suppressed cells is DERIVABLE if k == 1, or if the total equals the shown sum (all
suppressed cells 0) or the shown sum + 9k (all 9). Only a True/False flag is computed; no value
of a suppressed cell is computed, stored or printed. Derivable groups are dropped from the public
file (no values are altered, inferred or imputed).

Inputs : data/processed/heat_coded_mortality.csv (private, all WONDER breakdowns)
Outputs: data/processed/heat_coded_mortality_public.csv, output/qc/public_disclosure_check.json,
         data/processed/weekly_allcause_state_public.csv (all-cause counts only: the state-week U07.1
         columns are dropped because their suppressed cells could be recovered from WONDER state-year totals)
"""
import json, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
NONCONUS = ("Alaska", "Hawaii")


def derivable(k, shown, total):
    return bool(k == 1 or (k > 0 and total in (shown, shown + 9 * k)))


def check_groups(h):
    h = h.copy()
    h["sup"] = h.suppressed.astype(str) == "True"
    h["n"] = pd.to_numeric(h.deaths, errors="coerce")
    tot = h[h.stratifier == "mmwr_year"].set_index(["construct", "mmwr_year"]).n
    res = []
    for (src, con, yr), g in h[h.stratifier != "mmwr_year"].groupby(["source_file", "construct", "mmwr_year"]):
        if "state" in g.stratifier.iloc[0]:
            g = g[~g.state.fillna("").str.contains("|".join(NONCONUS))]
        k = int(g.sup.sum())
        flag = derivable(k, float(g.n[~g.sup].sum()), float(tot.get((con, yr)))) if k else False
        res.append({"source_file": src, "construct": con, "mmwr_year": yr, "stratifier": g.stratifier.iloc[0],
                    "cells": len(g), "suppressed": k, "disclosive": flag})
    return pd.DataFrame(res)


def main():
    h = pd.read_csv(P("data", "processed", "heat_coded_mortality.csv"), dtype=str)
    chk = check_groups(h)
    bad = chk[chk.disclosive]
    drop = set(zip(bad.source_file, bad.construct, bad.mmwr_year))
    keep = [(s, c, y) not in drop for s, c, y in zip(h.source_file, h.construct, h.mmwr_year)]
    pub = h[keep]
    pub.to_csv(P("data", "processed", "heat_coded_mortality_public.csv"), index=False)
    out = {"rule": "drop group if k==1, or total == shown sum, or total == shown sum + 9k (k suppressed cells)",
           "groups_checked": int(len(chk)), "groups_with_suppression": int((chk.suppressed > 0).sum()),
           "disclosive_groups_dropped": bad[["source_file", "construct", "mmwr_year"]].to_dict("records"),
           "rows_private": int(len(h)), "rows_public": int(len(pub))}
    pchk = check_groups(pub)
    out["public_file_disclosive_groups"] = int(pchk.disclosive.sum())
    w = pd.read_csv(P("data", "processed", "weekly_allcause_state.csv"), dtype={"state_fips": str})
    assert w.deaths_suppressed.sum() == 0 and w.deaths.notna().all()
    w.drop(columns=[c for c in w if c.startswith("u071")]).to_csv(P("data", "processed", "weekly_allcause_state_public.csv"), index=False)
    out["weekly_allcause_public"] = {"rows": int(len(w)), "suppressed_cells": 0, "dropped_columns": [c for c in w if c.startswith("u071")]}
    json.dump(out, open(P("output", "qc", "public_disclosure_check.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
    return 1 if out["public_file_disclosive_groups"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
