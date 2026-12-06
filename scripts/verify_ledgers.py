"""Check local raw files against the acquisition ledgers (SHA-256, size). Raw files are not in git;
a missing file is reported as ABSENT (re-acquire with the fetch_* scripts), a mismatch fails."""
import glob, hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def records():
    for l in open(os.path.join(ROOT, "data", "metadata", "wonder_acquisition_ledger.jsonl")):
        r = json.loads(l)
        if r.get("sha256") and r.get("file"):
            yield os.path.join("data", "raw", "wonder", os.path.basename(r["file"])), r["sha256"]
    for m in glob.glob(os.path.join(ROOT, "data", "metadata", "*_ledger.json")) + \
            glob.glob(os.path.join(ROOT, "data", "raw", "*", "*manifest*.json")):
        d = json.load(open(m))
        items = d if isinstance(d, list) else d.get("files", d.get("records", d.get("items", [])))
        base = os.path.dirname(m)
        for r in items if isinstance(items, list) else []:
            f = r.get("file") or r.get("path") or r.get("destination") or r.get("local_path")
            if f and r.get("sha256"):
                f = f if f.startswith("data/") else os.path.relpath(os.path.join(base, os.path.basename(f)), ROOT)
                yield f, r["sha256"]


def main():
    ok = absent = bad = 0
    for f, s in records():
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            absent += 1
        elif sha(p) == s:
            ok += 1
        else:
            bad += 1; print("MISMATCH", f)
    print(f"ledger check: {ok} verified, {absent} absent locally, {bad} mismatched")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
