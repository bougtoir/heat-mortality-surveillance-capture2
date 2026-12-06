"""CDC WONDER D176 (Provisional MCD 2018-last week; final records for completed years) API client.

The WONDER API accepts national-only vital-statistics queries (no location group/limit).
Requests are POSTed from inside a wonder.cdc.gov tab of the session Chrome (Playwright CDP),
because VM curl receives HTTP 403. Default parameters are taken from the request-form dump
data/raw/source_pages/wonder_D176_form_dump.json; callers override specific parameters.
"""
import asyncio, json, os, re, time
from xml.sax.saxutils import escape
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORM = os.path.join(ROOT, "data", "raw", "source_pages", "wonder_D176_form_dump.json")
URL = "https://wonder.cdc.gov/controller/datarequest/D176"


def defaults():
    d = json.load(open(FORM))["els"]
    p = {}
    for e in d:
        n, t = e["n"], e["t"]
        if n.startswith(("finder-", "action-", "O_change_action")) or t in ("submit", "button"):
            continue
        if t == "radio":
            if e.get("c"):
                p[n] = [e["v"]]
        elif t == "checkbox":
            if e.get("c"):
                p.setdefault(n, []).append(e["v"])
        elif t.startswith("select"):
            sel = [o[0] for o in e.get("opts", []) if o[2]]
            p[n] = sel or ([e["opts"][0][0]] if e.get("opts") else [""])
        else:
            p[n] = [e.get("v", "").strip()]
    return p


def build_xml(over):
    p = defaults()
    p.update({k: (v if isinstance(v, list) else [v]) for k, v in over.items()})
    p["accept_datause_restrictions"] = ["true"]
    s = "<request-parameters>\n"
    for k, vs in p.items():
        s += f"<parameter>\n<name>{escape(k)}</name>\n" + "".join(f"<value>{escape(v)}</value>\n" for v in vs) + "</parameter>\n"
    return s + "</request-parameters>"


async def post_many(xmls):
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://localhost:29229")
        pg = await b.contexts[0].new_page()
        await pg.goto("https://wonder.cdc.gov/mcd.html", wait_until="domcontentloaded", timeout=90000)
        out = []
        for i, x in enumerate(xmls):
            if i:
                await asyncio.sleep(16)  # WONDER: >=15 s between API requests
            r = await pg.evaluate("""async ([u,x])=>{const b=new URLSearchParams();b.append('request_xml',x);b.append('accept_datause_restrictions','true');
                const r=await fetch(u,{method:'POST',body:b});return [r.status, await r.text()]}""", [URL, x])
            out.append(r)
        await pg.close()
        return out


def parse(xml_text):
    rows = []
    for r in re.findall(r"<r>(.*?)</r>", xml_text, re.S):
        rows.append([c[0] or c[1] for c in re.findall(r'<c (?:l|v)="([^"]*)"(?:[^>]*c="([^"]*)")?[^>]*/>', r)])
    return rows


RAW = os.path.join(ROOT, "data", "raw", "wonder")
LEDGER = os.path.join(ROOT, "data", "metadata", "wonder_acquisition_ledger.jsonl")


def save_raw(name, body, request, mode, status):
    """Persist an unmodified WONDER response and append a ledger record (never overwrite)."""
    import hashlib, datetime
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, name)
    if os.path.exists(path):
        raise SystemExit(f"refusing to overwrite raw file {path}")
    data = body.encode("utf-8")
    open(path, "wb").write(data)
    v = re.search(r'vintage="([^"]*)"', body)
    rec = {"file": os.path.relpath(path, ROOT), "url": URL, "dataset": "D176", "mode": mode,
           "http_status": status, "vintage": v.group(1) if v else None,
           "retrieved_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "request": request,
           "use_conditions": "CDC WONDER data use restrictions: statistical reporting/analysis only; "
                             "do not present or publish death counts of 9 or fewer (or rates based on them); no re-identification."}
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    open(LEDGER, "a").write(json.dumps(rec) + "\n")
    return rec


async def post_form(params_list):
    """Web-interface (subnational-capable) submission: form-encoded POST as the browser UI does."""
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://localhost:29229")
        pg = await b.contexts[0].new_page()
        await pg.goto("https://wonder.cdc.gov/mcd-icd10-provisional.html", wait_until="domcontentloaded", timeout=90000)
        if await pg.locator("input[name='action-I Agree']").count():
            await pg.click("input[name='action-I Agree']")
            await pg.wait_for_load_state("domcontentloaded")
        out = []
        for i, params in enumerate(params_list):
            if i:
                await asyncio.sleep(16)
            r = await pg.evaluate("""async ([u,ps])=>{const b=new URLSearchParams();for(const [k,v] of ps)b.append(k,v);
                const r=await fetch(u,{method:'POST',body:b});return [r.status, r.headers.get('content-type'), await r.text()]}""", [URL, params])
            out.append(r)
        await pg.close()
        return out


def form_params(over):
    p = defaults()
    p.update({k: (v if isinstance(v, list) else [v]) for k, v in over.items()})
    return [[k, v] for k, vs in p.items() for v in vs]
