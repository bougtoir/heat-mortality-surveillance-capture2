"""Stratum queries (protocol §11, run only after the primary gate is GO/STRONG GO):
all-cause residence state x MMWR week by age (<65, >=65) and 2013 urbanization (metro 1-4,
nonmetro 5-6) for primary years; C1/C2 CONUS x MMWR year by age stratum and by Census region.
'Not Stated' age is excluded from both age strata. Skips files already saved."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U
from fetch_wonder_coded import C1, C2, CON

PRIMARY = ["2018", "2019", "2022", "2023", "2024"]
AGE = {"lt65": ["1", "1-4", "5-14", "15-24", "25-34", "35-44", "45-54", "55-64"], "ge65": ["65-74", "75-84", "85+"]}
URB = {"metro": ["1", "2", "3", "4"], "nonmetro": ["5", "6"]}
WK = {"O_dates": "MMWR", "F_D176.V9": U.CONUS, "B_1": "D176.V9-level1", "B_2": "D176.V100-level2",
      "check:O_show_suppressed": 1, "check:O_show_zeros": 1}
Q = []
for y in PRIMARY:
    for a, v in AGE.items():
        Q.append((f"strata_allcause_state_mmwrweek_age{a}_{y}.html", {**WK, "F_D176.V100": [y], "V_D176.V5": v}, f"all-cause state x MMWR week, age {a}, {y}"))
    for u, v in URB.items():
        Q.append((f"strata_allcause_state_mmwrweek_{u}_{y}.html", {**WK, "F_D176.V100": [y], "V_D176.V19": v}, f"all-cause state x MMWR week, urbanization {u}, {y}"))
for lab, c in (("c1", C1), ("c2", C2)):
    for a, v in AGE.items():
        Q.append((f"strata_{lab}_conus_mmwryear_age{a}.html", {**CON, **c, "B_1": "D176.V100-level1", "V_D176.V5": v}, f"{lab} CONUS x MMWR year, age {a}"))
    Q.append((f"strata_{lab}_conus_region_mmwryear.html", {**CON, **c, "B_1": "D176.V10-level1", "B_2": "D176.V100-level1"}, f"{lab} CONUS x Census region x MMWR year"))
RAW = os.path.join(U.W.ROOT, "data", "raw", "wonder")
if __name__ == "__main__":
    todo = [q for q in Q if not os.path.exists(os.path.join(RAW, q[0]))]
    if todo:
        asyncio.run(U.run(todo))
