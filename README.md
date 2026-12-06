# heat_mortality_surveillance_capture

How much of the mortality burden associated with hot weather is explicitly captured as
heat-related mortality in routine U.S. death-certificate surveillance?

Three constructs are compared and are **not equivalent**:

| Construct | Definition |
|---|---|
| C1 underlying-coded | underlying cause X30 or P81.0 (CDC WONDER D176, residence, MMWR year) |
| C2 any-mention | X30, T67.0–T67.9 or P81.0 anywhere on the certificate |
| C3 model-based attributable | all-cause deaths statistically associated with hot weather above the minimum-mortality percentile (state × MMWR-week quasi-Poisson model, gridMET population-weighted temperature percentile) |

- Protocol, frozen before outcome data: `docs/HEAT_MORTALITY_CAPTURE_PROTOCOL.md`
- Gate report and verdict: `HEAT_MORTALITY_CAPTURE_GATE_REPORT.md`
- Public-data disclosure audit: `docs/PUBLIC_DATA_DISCLOSURE_AUDIT.md`

## Gate verdict

**GO** (F1–F6 pass, F7 fails, F8 passes). See `HEAT_MORTALITY_CAPTURE_GATE_REPORT.md`.

Primary result (CONUS, MMWR years 2018, 2019, 2022–2024): C1 4,382; C2 8,426;
C3 30,721 (95% interval 23,164–38,688); C2/C3 0.274; C1/C3 0.143; C2/C1 1.92.

**How to read these numbers.**

- C3 is a model-based estimate, **not a gold standard**, and not a count of identified
  uncoded, missed or misclassified deaths.
- C2/C3 is a construct-level comparison, not an individual-level coding sensitivity.
  Do not report it as "27.4% of heat deaths are captured".
- The size of the model-vs-coded gap (C3 − C2) **depends strongly on seasonal control**.
  With 2 Fourier harmonics instead of 3, C2/C3 is 1.28; with 4 it is 0.52. This instability
  is why the stability criterion F7 fails.

## Reproduction

### A. Directly reproducible from this repository (no CDC WONDER access)

```bash
pip install -r requirements.txt
make test              # unit tests, including the disclosure checks on the public tables
make reproduce-public  # refits the primary model and S1–S6, S8, S9 from committed tables,
                       # recomputes C1/C2/C3, capture metrics, S10 and the gate verdict, and
                       # fails unless the results equal the released tables and gate JSON
```

The inputs are `data/processed/state_week_tmean.csv` (gridMET exposure),
`data/processed/weekly_allcause_state_public.csv` (state × MMWR-week all-cause deaths, no
suppressed cells), `data/processed/heat_coded_mortality_public.csv` (C1/C2 national MMWR-year
totals and disclosure-controlled breakdowns) and `output/tables/coding_hierarchy_nchs.csv`
(national NCHS microdata aggregates). The Monte Carlo seed is fixed (`20261206`), so the
reproduction is deterministic. The released results were produced in two processes (primary to
S4 in the first, S5–S9 in the second, which restarted the random generator at the seed);
`make reproduce-public` repeats that order. S7 cannot be fitted from the public tables (no U07.1
counts), so the script draws and discards the same number of random values in its place; the
Monte Carlo intervals of S8 and S9 therefore match the released ones exactly. A clean run from the
public export reproduced every released table except the S7 row (verified byte-for-byte by
`scripts/check_gate_values.py`). It needs about 2 GB of RAM and takes about 10 minutes.

### B. Needs fresh CDC WONDER queries (cannot be run unattended)

Raw WONDER result pages are **not** distributed (CDC/NCHS data-use restrictions). The
analyses below rebuild them from new queries:

- `make coded`: C1/C2 tables (`scripts/fetch_wonder_coded.py`)
- `make allcause`: state × MMWR-week all-cause and U07.1 deaths (`scripts/fetch_wonder_allcause.py`)
- `make strata`: age, urbanization and region strata and F8 (`scripts/fetch_wonder_strata.py`, `scripts/fit_strata.py`)
- Sensitivity S7, all years with U07.1 removed. The public weekly table omits the state-week
  U07.1 counts because many of them are suppressed.

How the WONDER queries work:

- Each query is submitted through a real Chrome session driven by Playwright over CDP
  (`scripts/wonder_ui.py`, default `http://localhost:29229`). Direct scripted HTTP requests to
  the sub-national D176 forms are refused (HTTP 403).
- A person must accept the CDC WONDER data-use agreement in that browser first.
- The scripts wait at least 16 s between requests (WONDER requires at least 15 s).
- The query parameters, UTC time, size and SHA-256 of every response used here are recorded in
  `data/metadata/wonder_acquisition_ledger.jsonl`.
- D176 is a provisional database, so a fresh query can return slightly different counts. Run
  `python3 scripts/verify_ledgers.py` to check local files against the ledger.
- A fully unattended clean build is **not** possible: the WONDER steps need an interactive
  browser session and the data-use acceptance.

Other raw inputs are public and are re-downloaded by script, with ledgers in `data/metadata/`:

- gridMET daily tmmx/tmmn: `make gridmet`
- 2020 Census county population: `scripts/build_state_week_temperature.py`
- NCHS public-use multiple-cause files: `make nchs`, `make hierarchy`

Data-use conditions: this release follows the CDC WONDER Data Use Restrictions
(https://wonder.cdc.gov/DataUse.html). WONDER data may be used only for health statistical
reporting and analysis, and no attempt may be made to identify individuals. Sub-national
statistics of 1–9 deaths must not be presented, published or derived, by anyone using these files,
including by combining them with other WONDER queries.

The public files therefore contain no state-year all-cause totals, no value, estimate or bound of
any suppressed cell, and no code or example that computes a suppressed residual. The disclosure
check in `scripts/make_public_tables.py` returns only a True/False flag per table group. See
`docs/PUBLIC_DATA_DISCLOSURE_AUDIT.md`, including its residual cross-query limitation.
