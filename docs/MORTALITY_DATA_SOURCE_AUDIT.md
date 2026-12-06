# Mortality data-source audit

Retrieved 2026-12-06 (UTC). Page captures with SHA-256: `data/raw/source_pages/wonder_cdc_pages_manifest.json`;
NCHS documentation: `data/raw/nchs_docs/`. VM `curl` receives HTTP 403 from wonder.cdc.gov and
www.cdc.gov; all WONDER pages and queries were taken through the session Chrome (Playwright CDP).

| Source | Years | Status | Geography | Time | UCD | MCD | Suppression | Access | Suitability |
|---|---|---|---|---|---|---|---|---|---|
| 1. WONDER Underlying Cause (final, single race, D157 family) | 2018–2024 | final | nation/state/county, residence | year, month (no week) | yes | no | sub-national 0–9 | web UI; API national only | not needed: D176 has UCD + week |
| 2. WONDER Multiple Cause (final, single race) | 2018–2024 | final | nation/state/county, residence | year, month (no week) | yes | yes | sub-national 0–9 | web UI; API national only | month only; fallback if D176 unusable |
| 2b. WONDER Provisional MCD, 2018–last week (D176) | 2018–last week; 2018–2024 = final records | final ≤2024, provisional 2025–26 | nation, state, county; residence **or** occurrence; census region/division, HHS region; urbanization (2006/2013/2023) | MMWR year/week **or** year/month (not both) | yes | yes (record-axis, 4-char ICD-10) | sub-national counts 0–9 suppressed; national not suppressed; rates "unreliable" <20 | web UI (subnational, must be driven as the browser UI; form-encoded POST returns the About page); XML API = national only, ≥15 s between requests | **primary**: only source with UCD + MCD + MMWR week + residence state |
| 3. NCHS public-use MCD files (`mortYYYYus.zip`) | 1968–2024 on FTP | final | **no state/county** (positions 21–62 reserved); resident status (pos. 20) | month (65–66), weekday (85); no day | yes | yes (entity + record axis, 20 conditions) | none (no geography) | FTP download, ~100 MB/yr | national record-level hierarchy, W92 check, reconciliation |
| 4a. data.cdc.gov `3yf8-kanr` Weekly Counts of Deaths by State and Select Causes | 2014–2019 | final | jurisdiction of **occurrence** | MMWR week | selected causes only | no | flags for 1–9 | Socrata API | not used: occurrence basis, no heat codes, years end 2019 |
| 4b. data.cdc.gov `muzy-jte6` Weekly Provisional Counts | 2020–2023-09 | provisional, discontinued 2023-09-27 | occurrence | MMWR week | selected | COVID only | flags | Socrata API | not used: provisional, discontinued |
| 5/6. Successors | WONDER D176 is CDC's stated successor for weekly cause-specific counts; NVSS VSRR pages (captured) point to WONDER provisional | — | — | — | — | — | — | — | covered by 2b |

Key facts (verbatim sources in captures):
- WONDER API help: only national mortality data can be queried by API; location grouping or
  limiting requires the web interface; data-use restrictions must be accepted in the request.
- D176 notes: final data replace provisional when released (2024 final added 2026-02-18;
  2023: 2025-01-22; 2022: 2024-05-22; 2021: 2023-02-16; 2020: January 2022); external causes
  have a 6-month lag in provisional months only; reporting timeliness varies by state.
- D176 response vintage at first query: "November 21, 2026 as of November 29, 2026".
- Data-use agreement: statistical reporting and analysis only; do not present or publish
  death counts of 9 or fewer or rates based on them; no re-identification.
- Rates are not available by occurrence location; population is "Not Applicable" for
  MMWR-week rows.
- Exact date of death: not available in any source above (WONDER: week or month; public-use
  file: month + weekday). Dates are never reconstructed.
- Residence vs occurrence: D176 offers both; this project uses residence throughout. The
  public-use file includes foreign residents (resident status 4), which are excluded to match
  WONDER's U.S.-resident universe.

Redistribution: WONDER extracts may be shared only without cells ≤9 (sub-national);
public-use files are public. Raw WONDER responses are kept in `data/raw/wonder/`; any public
release excludes sub-national cells ≤9 (see suppression protocol).
