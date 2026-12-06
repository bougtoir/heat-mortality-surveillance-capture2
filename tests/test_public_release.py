import json, os, re, sys
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import make_public_tables as T

PUB = os.path.join(T.ROOT, "data", "processed")
TAB = os.path.join(T.ROOT, "output", "tables")
PRIMARY = ["2018", "2019", "2022", "2023", "2024"]
CON = ["C1_underlying", "C2_any_mention"]


def test_derivability_rule():
    assert T.derivable(1, 40, 45)          # single suppressed cell
    assert T.derivable(3, 40, 40)          # every suppressed cell would be 0
    assert T.derivable(2, 40, 58)          # every suppressed cell would be 9
    assert not T.derivable(2, 40, 49)
    assert not T.derivable(0, 40, 40)


def heat_public():
    h = pd.read_csv(os.path.join(PUB, "heat_coded_mortality_public.csv"), dtype=str)
    h["sup"] = h.suppressed == "True"; h["n"] = pd.to_numeric(h.deaths)
    return h


def test_public_heat_coded_has_no_derivable_cells():
    h = heat_public()
    assert not T.check_groups(h).disclosive.any()
    assert h[h.sup].deaths.isna().all()      # suppressed cells carry no value


def test_pooled_tables_not_derivable_from_public_files():
    h = heat_public()
    tot = h[h.stratifier == "mmwr_year"].set_index(["construct", "mmwr_year"]).n
    for f, strat, col in (("heat_coded_age10_primary_years.csv", "mmwr_year+age10", "age10"),
                          ("heat_coded_urbanization_2013_primary_years.csv", "mmwr_year+urbanization_2013", "urbanization_2013")):
        p = pd.read_csv(os.path.join(TAB, f), header=[0, 1], index_col=0, skiprows=[2])
        p = p[~p.index.astype(str).str.startswith("Total")]
        for c in CON:
            known, k = p[("known", c)].sum(), int(p[("supp", c)].sum())
            assert not T.derivable(k, known, sum(tot[(c, y)] for y in PRIMARY)), (f, c)
            yr = h[(h.stratifier == strat) & (h.construct == c) & h.mmwr_year.isin(PRIMARY)]
            yr = yr[~yr[col].fillna("").str.startswith("Total")]
            missing = [y for y in PRIMARY if y not in set(yr.mmwr_year)]
            if missing:  # years dropped from the public breakdown, recovered as a pooled remainder
                assert not T.derivable(k - int(yr.sup.sum()), known - yr.n.sum(),
                                       sum(tot[(c, y)] for y in missing)), (f, c, missing)
    s = pd.read_csv(os.path.join(TAB, "heat_coded_state_C2_primary_years.csv"))
    assert not T.derivable(int(s.supp.sum()), s.known.sum(), sum(tot[("C2_any_mention", y)] for y in PRIMARY))


def test_public_weekly_allcause_has_no_suppressed_or_u071_cells():
    w = pd.read_csv(os.path.join(PUB, "weekly_allcause_state_public.csv"))
    assert not any(c.startswith("u071") for c in w)
    assert w.deaths_suppressed.sum() == 0 and w.deaths.notna().all() and (w.deaths > 9).all()
    assert w.groupby(["state_fips", "mmwr_year"]).size().max() <= 53   # no state-year total rows


def test_no_suppressed_values_bounds_or_totals_in_export():
    q = json.load(open(os.path.join(T.ROOT, "output", "qc", "weekly_allcause_qc.json")))
    assert {r["deaths"] for r in q["week_not_available_rows"]} <= {"0", "10+", "suppressed"}
    for f in os.listdir(TAB):
        cols = " ".join(pd.read_csv(os.path.join(TAB, f), nrows=0).columns).lower()
        assert not re.search(r"upper|lower|bound|imput|residual|state_year_total", cols), f
