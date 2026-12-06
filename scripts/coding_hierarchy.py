"""Coding hierarchy from NCHS public-use multiple-cause files (national, record level; no
geography). U.S. residents only (resident status 1-3). Heat codes matched on record-axis
conditions (as WONDER MCD). Outputs output/tables/coding_hierarchy_nchs.csv and
output/tables/contributory_only_ucd_categories.csv. Calendar (data) year, month of death."""
import json, os, subprocess
from collections import Counter, defaultdict
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LED = json.load(open(os.path.join(ROOT, "data", "metadata", "nchs_public_use_ledger.json")))["files"]
OUT = os.path.join(ROOT, "output", "tables"); os.makedirs(OUT, exist_ok=True)


def is_heat(c):
    return c.startswith("X30") or c.startswith("T67") or c == "P810"


def ucd_cat(u):
    l, n = u[0], int(u[1:3]) if u[1:3].isdigit() else -1
    if l == "I" and 60 <= n <= 69: return "cerebrovascular"
    if l == "I": return "cardiovascular"
    if l == "J": return "respiratory"
    if l == "N" and n <= 39: return "renal"
    if l == "E": return "endocrine/metabolic"
    if l in "VWXY" or (l == "U" and n <= 3): return "external causes"
    return "other"


def main():
    rows, cats = [], defaultdict(Counter)
    for f in sorted(LED, key=lambda r: r["name"]):
        y = int(f["name"][4:8])
        proc = subprocess.Popen(["unzip", "-p", os.path.join(ROOT, f["path"])], stdout=subprocess.PIPE)  # handles Deflate64
        c = Counter()
        with proc.stdout as fh:
            for raw in fh:
                ln = raw.decode("latin-1")
                if ln[19] == "4":
                    continue
                c["residents"] += 1
                u = ln[145:149].strip()
                n = int(ln[340:342] or 0)
                rec = [ln[343 + 5 * k: 348 + 5 * k].strip() for k in range(n)]
                c1 = u in ("X30", "P810")
                hx = any(r.startswith("X30") for r in rec); ht = any(r.startswith("T67") for r in rec)
                hp = any(r == "P810" for r in rec); w92 = any(r.startswith("W92") for r in rec)
                c2 = hx or ht or hp
                m = int(ln[64:66])
                if c1: c["C1"] += 1; c[f"C1_m{m:02d}"] += 1
                if c1 and not c2: c["C1_not_in_C2"] += 1
                if c2:
                    c["C2"] += 1; c[f"C2_m{m:02d}"] += 1
                    c["C2_X30"] += hx; c["C2_T67"] += ht; c["C2_P810"] += hp
                    c["C2_T67_without_X30"] += ht and not hx
                    c["C2_T67_without_X30_with_W92"] += ht and not hx and w92
                    c["C2_with_W92"] += w92
                    c["C2_excl_W92"] += not w92
                    c["C2_X30_or_T67"] += hx or ht
                    if not c1:
                        c["C2_contrib_only"] += 1; cats[y][ucd_cat(u)] += 1
                        cats[y]["__ucd_" + u[:3]] += 1
                    age = ln[69:73]
                    if age[0] == "1" and age[1:] != "999":
                        c["C2_age65plus"] += int(age[1:]) >= 65
        if proc.wait() != 0:
            raise SystemExit(f"unzip failed for {f['name']}")
        rows.append({"year": y, **c}); print(y, c["C2"], c["C1"], flush=True)
    pd.DataFrame(rows).fillna(0).to_csv(os.path.join(OUT, "coding_hierarchy_nchs.csv"), index=False)
    cr = []
    for y, cc in cats.items():
        for k, v in cc.items():
            cr.append({"year": y, "category": k, "deaths": v})
    pd.DataFrame(cr).to_csv(os.path.join(OUT, "contributory_only_ucd_categories.csv"), index=False)


if __name__ == "__main__":
    main()
