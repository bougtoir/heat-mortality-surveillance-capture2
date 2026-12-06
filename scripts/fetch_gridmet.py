"""Download gridMET daily tmmx/tmmn for years not already held by heat_accidents_mortality,
and register read-only references (with SHA-256) to the existing 2016-2022 files.
Never overwrites raw files. Ledger: data/metadata/gridmet_ledger.json"""
import datetime, hashlib, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "gridmet")
OLD = os.path.join(os.path.dirname(ROOT), "heat_accidents_mortality", "data", "raw", "gridmet")
LEDGER = os.path.join(ROOT, "data", "metadata", "gridmet_ledger.json")
URL = "https://www.northwestknowledge.net/metdata/data/{v}_{y}.nc"
YEARS = range(2017, 2025)
USE = "gridMET (Abatzoglou 2013), University of Idaho; public, CC0/attribution requested"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {"files": []}
    known = {f["name"]: f for f in led["files"]}
    fail = []
    for y in YEARS:
        for v in ("tmmx", "tmmn"):
            name = f"{v}_{y}.nc"
            local, old = os.path.join(RAW, name), os.path.join(OLD, name)
            if name in known:
                p = os.path.join(ROOT, known[name]["path"]) if not os.path.isabs(known[name]["path"]) else known[name]["path"]
                if not os.path.exists(p) and not os.path.exists(local):  # clean checkout: re-download, never re-ledger
                    os.makedirs(RAW, exist_ok=True)
                    urllib.request.urlretrieve(known[name]["url"], local + ".part")
                    os.replace(local + ".part", local if sha(local + ".part") == known[name]["sha256"] else local + ".mismatch")
                p = p if os.path.exists(p) else local
                if not os.path.exists(p) or sha(p) != known[name]["sha256"]:
                    fail.append(name); print("INTEGRITY FAIL", name)
                continue
            if os.path.exists(old):
                rec = {"name": name, "path": old, "origin": "heat_accidents_mortality (read-only reference)",
                       "url": URL.format(v=v, y=y)}
            else:
                os.makedirs(RAW, exist_ok=True)
                urllib.request.urlretrieve(URL.format(v=v, y=y), local + ".part")
                os.replace(local + ".part", local)
                rec = {"name": name, "path": os.path.relpath(local, ROOT), "origin": "downloaded by this project",
                       "url": URL.format(v=v, y=y)}
            p = rec["path"] if os.path.isabs(rec["path"]) else os.path.join(ROOT, rec["path"])
            rec.update(bytes=os.path.getsize(p), sha256=sha(p), use_conditions=USE,
                       registered_utc=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))
            led["files"].append(rec); known[name] = rec
            print(name, rec["bytes"], rec["origin"], flush=True)
            json.dump(led, open(LEDGER, "w"), indent=1)
    if fail:
        sys.exit(f"{len(fail)} gridMET file(s) failed integrity: {fail}")


if __name__ == "__main__":
    main()
