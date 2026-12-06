"""Population-weighted state × MMWR-week mean temperature from gridMET (protocol §5).

county value = mean of gridMET cells whose centres fall in the county polygon (cb_2018 500k;
nearest cell to the polygon centroid when none falls inside); state value = county values
weighted by 2020 Decennial Census county population (P1_001N). Tmean = (tmmx + tmmn)/2, K→°C.
Weekly value = mean over the 7 days of the MMWR week (Sunday–Saturday).
Outputs: data/processed/state_day_tmean.csv, data/processed/state_week_tmean.csv,
         output/qc/exposure_qc.json
"""
import datetime, hashlib, json, os, sys, urllib.request, zipfile
import numpy as np, pandas as pd, geopandas as gpd, xarray as xr
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLDGEO = os.path.join(os.path.dirname(ROOT), "heat_accidents_mortality", "data", "raw", "geo", "cb_2018_us_county_500k.zip")
GEO_URL = "https://www2.census.gov/geo/tiger/GENZ2018/shp/cb_2018_us_county_500k.zip"
GEO_SHA = "aaa866af327754e1b80aa87bfb97b04a7209f4f871075aef84affb8f0b3afe67"
if not os.path.exists(OLDGEO):  # clean checkout: fetch the same Census cartographic boundary file
    OLDGEO = os.path.join(ROOT, "data", "raw", "geo", os.path.basename(OLDGEO))
    if not os.path.exists(OLDGEO):
        os.makedirs(os.path.dirname(OLDGEO), exist_ok=True)
        urllib.request.urlretrieve(GEO_URL, OLDGEO + ".part"); os.replace(OLDGEO + ".part", OLDGEO)
CENSUS = os.path.join(ROOT, "data", "raw", "census", "dec2020_pl_P1_001N_county.json")
GLED = json.load(open(os.path.join(ROOT, "data", "metadata", "gridmet_ledger.json")))["files"]
PROC = os.path.join(ROOT, "data", "processed"); QC = os.path.join(ROOT, "output", "qc")
CONUS_EXCL = {"02", "15", "60", "66", "69", "72", "78"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def census():
    if not os.path.exists(CENSUS):
        os.makedirs(os.path.dirname(CENSUS), exist_ok=True)
        url = "https://api.census.gov/data/2020/dec/pl?get=P1_001N&for=county:*"
        b = urllib.request.urlopen(url + "&key=" + os.environ["CENSUS_API_KEY"], timeout=120).read()
        open(CENSUS, "wb").write(b)
        lp = os.path.join(ROOT, "data", "metadata", "census_ledger.json")
        if os.path.exists(lp):  # clean checkout: keep the original record, require an identical response
            if hashlib.sha256(b).hexdigest() != json.load(open(lp))["sha256"]:
                os.replace(CENSUS, CENSUS + ".mismatch"); sys.exit("census response differs from ledger")
            return census()
        led = {"url": url + "&key=<CENSUS_API_KEY>", "path": os.path.relpath(CENSUS, ROOT), "bytes": len(b),
               "sha256": hashlib.sha256(b).hexdigest(),
               "retrieved_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
               "use_conditions": "U.S. Census Bureau public data"}
        json.dump(led, open(os.path.join(ROOT, "data", "metadata", "census_ledger.json"), "w"), indent=1)
    rows = json.load(open(CENSUS))
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["GEOID"] = df.state + df.county; df["pop"] = df.P1_001N.astype(int)
    return df[["GEOID", "pop"]]


def gpath(v, y):
    r = next(f for f in GLED if f["name"] == f"{v}_{y}.nc")
    p = r["path"] if os.path.isabs(r["path"]) else os.path.join(ROOT, r["path"])
    return p if os.path.exists(p) else os.path.join(ROOT, "data", "raw", "gridmet", r["name"])  # re-fetched by fetch_gridmet.py


def main():
    if sha(OLDGEO) != GEO_SHA:
        sys.exit(f"county boundary file differs from the one used ({OLDGEO})")
    os.makedirs(PROC, exist_ok=True); os.makedirs(QC, exist_ok=True)
    cty = gpd.read_file(f"zip://{OLDGEO}")
    cty = cty[~cty.STATEFP.isin(CONUS_EXCL)].to_crs(4326)
    pop = census(); cty = cty.merge(pop, on="GEOID", how="left")
    ds = xr.open_dataset(gpath("tmmx", 2018))
    lon, lat = ds.lon.values, ds.lat.values
    mask = np.isfinite(ds.air_temperature.isel(day=180).values)
    ds.close()
    LO, LA = np.meshgrid(lon, lat)
    ii, jj = np.nonzero(mask)
    pts = gpd.GeoDataFrame({"i": ii, "j": jj}, geometry=gpd.points_from_xy(LO[ii, jj], LA[ii, jj]), crs=4326)
    jn = gpd.sjoin(pts, cty[["GEOID", "geometry"]], predicate="within", how="inner")
    have = set(jn.GEOID)
    miss = cty[~cty.GEOID.isin(have)]
    tree = cKDTree(np.c_[LO[ii, jj], LA[ii, jj]])
    extra = []
    for _, r in miss.iterrows():
        c = r.geometry.representative_point(); _, k = tree.query([c.x, c.y])
        extra.append({"i": ii[k], "j": jj[k], "GEOID": r.GEOID})
    m = pd.concat([jn[["i", "j", "GEOID"]], pd.DataFrame(extra)], ignore_index=True)
    geoids = sorted(cty.GEOID); gidx = {g: n for n, g in enumerate(geoids)}
    m["c"] = m.GEOID.map(gidx)
    ncell = np.bincount(m.c, minlength=len(geoids))
    cpop = cty.set_index("GEOID").loc[geoids, "pop"].values.astype(float)
    cstate = np.array([g[:2] for g in geoids]); states = sorted(set(cstate))
    W = np.zeros((len(states), len(geoids)))
    for s_i, s in enumerate(states):
        sel = cstate == s; W[s_i, sel] = cpop[sel] / cpop[sel].sum()
    flat = m.i.values * len(lon) + m.j.values
    out = []
    for y in range(2017, 2025):
        dx, dn = xr.open_dataset(gpath("tmmx", y)), xr.open_dataset(gpath("tmmn", y))
        days = pd.to_datetime(dx.day.values)
        assert (days == pd.to_datetime(dn.day.values)).all()
        for a in range(0, len(days), 31):
            sl = slice(a, min(a + 31, len(days)))
            tx = dx.air_temperature.isel(day=sl).values.reshape(-1, len(lat) * len(lon))[:, flat]
            tn = dn.air_temperature.isel(day=sl).values.reshape(-1, len(lat) * len(lon))[:, flat]
            tm = (tx + tn) / 2 - 273.15
            for d in range(tm.shape[0]):
                v = tm[d]; ok = np.isfinite(v)
                csum = np.bincount(m.c.values[ok], weights=v[ok], minlength=len(geoids))
                cnt = np.bincount(m.c.values[ok], minlength=len(geoids))
                cval = np.where(cnt > 0, csum / np.maximum(cnt, 1), np.nan)
                if np.isnan(cval).any():
                    raise SystemExit(f"county without valid cells on {days[a + d].date()}")
                for s_i, s in enumerate(states):
                    out.append((days[a + d].date(), s, float(W[s_i] @ cval)))
        dx.close(); dn.close(); print(y, flush=True)
    day = pd.DataFrame(out, columns=["date", "state_fips", "tmean_c"])
    day.to_csv(os.path.join(PROC, "state_day_tmean.csv"), index=False)
    d = pd.to_datetime(day.date)
    # MMWR week: Sunday–Saturday; MMWR year = year of the week's Wednesday... defined via week containing Jan 4? CDC: first week has ≥4 days in the year.
    sat = d + pd.to_timedelta((5 - d.dt.dayofweek) % 7, unit="D")  # week-ending Saturday
    wed = sat - pd.Timedelta(days=3)
    my = wed.dt.year
    jan1 = pd.to_datetime(my.astype(str) + "-01-01")
    first_sat = jan1 + pd.to_timedelta((5 - jan1.dt.dayofweek) % 7, unit="D")
    first_sat = first_sat.where((first_sat - jan1).dt.days >= 3, first_sat + pd.Timedelta(days=7))
    day["mmwr_year"] = my.values; day["mmwr_week"] = (((sat - first_sat).dt.days // 7) + 1).values
    day["week_ending"] = sat.dt.date.values
    wk = day.groupby(["state_fips", "mmwr_year", "mmwr_week", "week_ending"]).agg(tmean_c=("tmean_c", "mean"), ndays=("tmean_c", "size")).reset_index()
    wk = wk[wk.ndays == 7]
    wk.to_csv(os.path.join(PROC, "state_week_tmean.csv"), index=False)
    qc = {"n_counties": len(geoids), "counties_without_cell_centre": int(len(miss)), "cells_used": int(len(m)),
          "states": len(states), "counties_missing_pop": int(np.isnan(cpop).sum()),
          "weeks_per_year": wk.groupby("mmwr_year").mmwr_week.nunique().to_dict(),
          "county_shapefile_sha256": sha(OLDGEO), "county_shapefile_path": OLDGEO}
    json.dump(qc, open(os.path.join(QC, "exposure_qc.json"), "w"), indent=1, default=int)
    print(qc)


if __name__ == "__main__":
    main()
