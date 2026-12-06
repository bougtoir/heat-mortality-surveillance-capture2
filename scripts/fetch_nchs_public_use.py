"""Download NCHS public-use multiple-cause mortality files (national, record level) with ledger.
Never overwrites; verifies existing files against the ledger."""
import datetime, hashlib, json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "nchs"); os.makedirs(RAW, exist_ok=True)
LEDGER = os.path.join(ROOT, "data", "metadata", "nchs_public_use_ledger.json")
BASE = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/DVS/mortality/mort{y}us.zip"
YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {"files": []}
known = {f["name"]: f for f in led["files"]}; fail = []
for y in YEARS:
    name = f"mort{y}us.zip"; p = os.path.join(RAW, name)
    if name in known:
        if not os.path.exists(p):  # clean checkout: re-download, keep the original ledger record
            os.makedirs(RAW, exist_ok=True)
            urllib.request.urlretrieve(known[name]["url"], p + ".part")
            os.replace(p + ".part", p if sha(p + ".part") == known[name]["sha256"] else p + ".mismatch")
        if not os.path.exists(p) or sha(p) != known[name]["sha256"]: fail.append(name)
        continue
    if os.path.exists(p): fail.append(name + " (unledgered file present)"); continue
    url = BASE.format(y=y)
    with urllib.request.urlopen(url, timeout=600) as r:
        lm = r.headers.get("Last-Modified")
        with open(p + ".part", "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b)
    os.replace(p + ".part", p)
    rec = {"name": name, "url": url, "path": os.path.relpath(p, ROOT), "last_modified": lm,
           "bytes": os.path.getsize(p), "sha256": sha(p),
           "retrieved_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "use_conditions": "NCHS public-use file; public; NCHS data use agreement (no re-identification)"}
    led["files"].append(rec); json.dump(led, open(LEDGER, "w"), indent=1); print(name, rec["bytes"], flush=True)
if fail: sys.exit(f"integrity failures: {fail}")
