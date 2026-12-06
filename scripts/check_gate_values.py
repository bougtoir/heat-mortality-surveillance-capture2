"""Fail if the reproduced primary results differ from the values reported in the gate report."""
import json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = lambda *a: os.path.join(ROOT, "output", *a)


def main():
    s = pd.read_csv(T("tables", "model_summary.csv")).set_index("label").loc["primary"]
    c = pd.read_csv(T("tables", "capture_metrics.csv"))
    c = c[(c.spec == "primary") & (c.unit == "pooled")].iloc[0]
    v = json.load(open(T("qc", "gate_verdict.json")))
    got = {"pref": s.pref, "rr": round(s.rr_p99, 3), "rr_lo": round(s.rr_p99_lo, 3), "rr_hi": round(s.rr_p99_hi, 3),
           "C1": int(c.C1_underlying), "C2": int(c.C2_any_mention), "C3": round(c.C3_model_based_attributable), "C3_lo": round(c.C3_lo), "C3_hi": round(c.C3_hi),
           "C1/C3": round(c.explicit_coding_fraction, 3), "C2/C3": round(c.surveillance_capture_fraction, 3),
           "C2/C1": round(c.coding_expansion, 2), "verdict": v["verdict"],
           **{k: v["criteria"][k] for k in ("F1", "F2", "F3", "F4", "F5", "F6", "F7")}}
    exp = {"pref": 82, "rr": 1.031, "rr_lo": 1.024, "rr_hi": 1.038, "C1": 4382, "C2": 8426, "C3": 30721,
           "C3_lo": 23164, "C3_hi": 38688, "C1/C3": 0.143, "C2/C3": 0.274, "C2/C1": 1.92, "verdict": "GO",
           "F1": True, "F2": True, "F3": True, "F4": True, "F5": True, "F6": True, "F7": False}
    diff = {k: (got[k], exp[k]) for k in exp if got[k] != exp[k]}
    print("gate values:", "UNCHANGED" if not diff else f"CHANGED {diff}")
    ref = sys.argv[1] if len(sys.argv) > 1 else None  # snapshot of the released output/ to compare against
    if ref:
        for t in ("capture_metrics.csv", "model_summary.csv", "s10_coded_definition_sensitivity.csv"):
            a, b = pd.read_csv(os.path.join(ref, "tables", t)), pd.read_csv(T("tables", t))
            k = a.columns[0]
            a = a[a[k].isin(b[k])].reset_index(drop=True)
            num = a.select_dtypes("number").columns
            same = a.shape == b.shape and np.allclose(a[num].to_numpy(float), b[num].to_numpy(float), rtol=1e-9, equal_nan=True)
            missing = sorted(set(pd.read_csv(os.path.join(ref, "tables", t))[k].astype(str)) - set(b[k].astype(str)))
            print(f"{t}: {'IDENTICAL' if same else 'DIFFERENT'} to released table" + (f" (not rerun: {missing})" if missing else ""))
            diff = diff or not same
        for j in ("gate_criteria_F1_F7.json", "gate_verdict.json"):
            a, b = json.load(open(os.path.join(ref, "qc", j))), json.load(open(T("qc", j)))
            a, b = ({k: v for k, v in x.items() if k != "F7_detail"} for x in (a, b))
            print(f"{j}: {'IDENTICAL' if a == b else 'DIFFERENT'}"); diff = diff or a != b
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
