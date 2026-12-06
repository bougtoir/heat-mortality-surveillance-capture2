"""Fetch heat-coded (C1 underlying, C2 any-mention) death counts from CDC WONDER D176 (web UI).
Residence basis; protocol docs/HEAT_MORTALITY_CAPTURE_PROTOCOL.md. Skips files already saved."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_ui as U

C2 = {"O_mcd": "D176.V13", "V_D176.V13": U.HEAT_MCD}
C1 = {"O_ucd": "D176.V2", "F_D176.V2": U.HEAT_UCD}
BASE = {"O_dates": "MMWR", "F_D176.V100": U.YEARS, "check:O_show_suppressed": 1, "check:O_show_zeros": 1}
CON = {**BASE, "F_D176.V9": U.CONUS}
Q = [
 ("c2_mcd_heat_conus_mmwryear_try2.html", {**CON, **C2, "B_1": "D176.V100-level1"}, "C2 CONUS x MMWR year"),
 ("c1_ucd_heat_conus_mmwryear.html", {**CON, **C1, "B_1": "D176.V100-level1"}, "C1 CONUS x MMWR year"),
 ("c2_mcd_heat_conus_mmwrweek.html", {**CON, **C2, "B_1": "D176.V100-level2"}, "C2 CONUS x MMWR week"),
 ("c1_ucd_heat_conus_mmwrweek.html", {**CON, **C1, "B_1": "D176.V100-level2"}, "C1 CONUS x MMWR week"),
 ("c2_mcd_heat_state_mmwryear.html", {**BASE, **C2, "B_1": "D176.V9-level1", "B_2": "D176.V100-level1"}, "C2 residence state (51) x MMWR year"),
 ("c1_ucd_heat_state_mmwryear.html", {**BASE, **C1, "B_1": "D176.V9-level1", "B_2": "D176.V100-level1"}, "C1 residence state (51) x MMWR year"),
 ("c2_mcd_heat_conus_year_age10.html", {**CON, **C2, "B_1": "D176.V100-level1", "B_2": "D176.V5"}, "C2 CONUS x MMWR year x 10-yr age"),
 ("c1_ucd_heat_conus_year_age10.html", {**CON, **C1, "B_1": "D176.V100-level1", "B_2": "D176.V5"}, "C1 CONUS x MMWR year x 10-yr age"),
 ("c2_mcd_heat_conus_year_urb2013.html", {**CON, **C2, "B_1": "D176.V100-level1", "B_2": "D176.V19"}, "C2 CONUS x MMWR year x 2013 urbanization (residence)"),
 ("c1_ucd_heat_conus_year_urb2013.html", {**CON, **C1, "B_1": "D176.V100-level1", "B_2": "D176.V19"}, "C1 CONUS x MMWR year x 2013 urbanization (residence)"),
 ("c2_mcd_heat_conus_year_ucdchapter.html", {**CON, **C2, "B_1": "D176.V100-level1", "B_2": "D176.V2-level1"}, "C2 CONUS x MMWR year x underlying-cause ICD chapter"),
]
RAW = os.path.join(U.W.ROOT, "data", "raw", "wonder")
if __name__ == "__main__":
    todo = [q for q in Q if not os.path.exists(os.path.join(RAW, q[0]))]
    if todo:
        asyncio.run(U.run(todo))
