"""Fetch all-cause deaths by residence state (CONUS 49) x MMWR week, one query per MMWR year,
and underlying COVID-19 (U07.1) deaths for sensitivity S7, from CDC WONDER D176 (web UI)."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U

BASE = {"O_dates": "MMWR", "F_D176.V9": U.CONUS, "B_1": "D176.V9-level1", "B_2": "D176.V100-level2",
        "check:O_show_suppressed": 1, "check:O_show_zeros": 1}
Q = [(f"allcause_conus_state_mmwrweek_{y}.html", {**BASE, "F_D176.V100": [y]}, f"all-cause CONUS residence state x MMWR week {y}") for y in U.YEARS]
Q += [(f"covid_u071_ucd_conus_state_mmwrweek_{y}.html", {**BASE, "F_D176.V100": [y], "O_ucd": "D176.V2", "F_D176.V2": ["U07.1"]},
       f"underlying U07.1 CONUS residence state x MMWR week {y}") for y in ["2020", "2021", "2022", "2023", "2024"]]
RAW = os.path.join(U.W.ROOT, "data", "raw", "wonder")
todo = [q for q in Q if not os.path.exists(os.path.join(RAW, q[0]))]
if todo:
    asyncio.run(U.run(todo))
