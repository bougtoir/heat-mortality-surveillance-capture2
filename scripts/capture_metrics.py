"""S10 coded-definition sensitivity (NCHS microdata, national calendar years) and the final
mechanical gate verdict from F1–F7 (fit_weekly_model.py) and F8 (fit_strata.py)."""
import json, os
import numpy as np, pandas as pd
import pickle
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
PRIMARY = [2018, 2019, 2022, 2023, 2024]


def main():
    h = pd.read_csv(P("output", "tables", "coding_hierarchy_nchs.csv")).fillna(0).set_index("year").loc[PRIMARY]
    r = pickle.load(open(P("output", "cache", "primary.pkl"), "rb"))
    c3, s = r["an"]["pooled"]["est"], r["an"]["pooled"]["draws"]
    rows = []
    for lab, col in (("C2 all (microdata, national)", "C2"), ("S10a X30 only", "C2_X30"),
                     ("S10b X30 or T67 (no P81.0)", "C2_X30_or_T67"), ("S10c excluding W92 co-mention", "C2_excl_W92"),
                     ("C1 (microdata, national)", "C1")):
        n = float(h[col].sum())
        rows.append({"definition": lab, "deaths_primary_years": n, "fraction_of_C3_primary": n / c3,
                     "lo": float(np.percentile(n / s, 2.5)), "hi": float(np.percentile(n / s, 97.5))})
    pd.DataFrame(rows).to_csv(P("output", "tables", "s10_coded_definition_sensitivity.csv"), index=False)
    F = json.load(open(P("output", "qc", "gate_criteria_F1_F7.json")))
    f8p = P("output", "qc", "gate_criterion_F8_strata.json")
    F8 = json.load(open(f8p))["F8"] if os.path.exists(f8p) else None
    f = {k: F[k] for k in ("F1", "F2", "F3", "F4", "F5", "F6", "F7")}; f["F8"] = F8
    if not (f["F1"] and f["F2"] and f["F3"]):
        v = "NO-GO"
    elif all(f[k] for k in ("F4", "F5", "F6")):
        v = "STRONG GO" if (f["F7"] and f["F8"]) else "GO"
    else:
        v = "PARTIAL GO"
    json.dump({"criteria": f, "verdict": v}, open(P("output", "qc", "gate_verdict.json"), "w"), indent=1)
    print(pd.DataFrame(rows).round(3).to_string()); print(f, v)


if __name__ == "__main__":
    main()
