"""Drive the CDC WONDER D176 web form (subnational queries are web-only) through the session
Chrome (Playwright CDP), save each unmodified result page to data/raw/wonder/ with a ledger
record, and parse the result table. Suppressed cells are kept as the string 'Suppressed'."""
import asyncio, html as H, os, re, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonder_api as W

ENTRY = "https://wonder.cdc.gov/mcd-icd10-provisional.html"
ALL_STATES = ["01","02","04","05","06","08","09","10","11","12","13","15","16","17","18","19","20","21",
              "22","23","24","25","26","27","28","29","30","31","32","33","34","35","36","37","38","39",
              "40","41","42","44","45","46","47","48","49","50","51","53","54","55","56"]
CONUS = [s for s in ALL_STATES if s not in ("02", "15")]
YEARS = [str(y) for y in range(2018, 2025)]
HEAT_MCD = ["X30", "T67", "P81.0"]
HEAT_UCD = ["X30", "P81.0"]

JS_SELECT = """([name, vals]) => { const s = document.querySelector(`select[name="${name}"]`);
  if (!s) return 'missing';
  for (const o of s.options) o.selected = false;
  for (const v of vals) { let o = [...s.options].find(o => o.value === v);
    if (!o) { o = new Option(v, v); s.add(o); } o.selected = true; }
  return [...s.selectedOptions].map(o => o.value).join(','); }"""


async def run(queries):
    """queries: list of (filename, settings dict, description). settings values: str|list.
    Radio names are given with value; select-multiple names with list; 'check:<name>' to tick."""
    res = []
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://localhost:29229")
        pg = await b.contexts[0].new_page()
        for n, (fname, st, desc) in enumerate(queries):
            if n:
                await asyncio.sleep(16)
            await pg.goto(ENTRY, wait_until="domcontentloaded", timeout=120000)
            if await pg.locator("input[name='action-I Agree']").count():
                await pg.click("input[name='action-I Agree']"); await pg.wait_for_load_state("domcontentloaded")
            for k in ("O_dates", "O_ucd", "O_mcd", "O_location"):
                if k in st:
                    await pg.check(f"input[name='{k}'][value='{st[k]}']"); await pg.wait_for_timeout(800)
            for k, v in st.items():
                if k in ("O_dates", "O_ucd", "O_mcd", "O_location"):
                    continue
                if k.startswith("check:"):
                    loc = pg.locator(f"input[name='{k[6:]}']")
                    if await loc.count(): await loc.first.check()
                    continue
                if k.startswith("V_") and await pg.locator(f"textarea[name='{k}']").count():
                    await pg.fill(f"textarea[name='{k}']", "\n".join(v if isinstance(v, list) else [v])); continue
                r = await pg.evaluate(JS_SELECT, [k, v if isinstance(v, list) else [v]])
                if r == "missing":
                    raise SystemExit(f"form element {k} not found")
            await pg.click("input[name='action-Send']", no_wait_after=True, timeout=60000)
            await pg.wait_for_function("document.title.includes('Results Form') && document.readyState !== 'loading'", timeout=900000)
            await pg.wait_for_load_state("domcontentloaded", timeout=600000)
            body = await pg.content()
            if "Results Form" not in await pg.title():
                raise SystemExit(f"{fname}: unexpected page {await pg.title()}")
            rec = W.save_raw(fname, body, {"interface": "web UI (Playwright)", **st}, desc, 200)
            res.append((fname, body, rec))
            print("saved", fname, rec["bytes"], flush=True)
        await pg.close()
    return res


def criteria(body):
    t = re.sub(r"<[^>]+>", " ", body); t = H.unescape(re.sub(r"\s+", " ", t))
    i = t.find("Query Criteria")
    return t[i:i + 2500] if i >= 0 else ""


def parse(body, ngroups):
    i = body.find("<tbody>", body.find('class="response-form"'))
    rows = []
    last = [None] * ngroups
    for tr in re.findall(r"<tr>(.*?)</tr>", body[i:body.find("</tbody>", i)], re.S):
        ths = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", tr, re.S)]
        tds = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if not tds:
            continue
        labs = last[:ngroups - len(ths)] + ths if len(ths) < ngroups else ths[:ngroups]
        last = labs
        rows.append(labs + tds)
    return rows
