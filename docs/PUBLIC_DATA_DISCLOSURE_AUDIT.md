# Public data disclosure audit

Scope: every file that could go to the public mirror `bougtoir/heat-mortality-surveillance-capture2`.
This audit changes no count, model result, gate criterion or verdict.

## Rules applied

1. **No suppressed value is shown.** CDC WONDER suppresses sub-national counts of 1–9. Suppressed
   cells stay `deaths` = empty and `suppressed` = True. They are never set to 0, imputed or bounded.
2. **No suppressed value is derivable inside the export.** Each table group that has a published
   total (for example the C1 age table for one MMWR year, with the national C1 total for that
   year) is checked by `scripts/make_public_tables.py`:
   - k = number of suppressed cells in the group
   - The group is disclosive if k = 1, or if the total equals the sum of the shown cells (every
     suppressed cell 0) or that sum + 9k (every suppressed cell 9).
   - The check returns only True/False. No suppressed value, sum of suppressed values or bound is
     computed into any output, document or log.
   - Disclosive groups are **removed** from the public file. No value is altered.
3. **No restricted record-level data.** NCHS public-use microdata is used only as national
   year-level aggregates.
4. **No raw source captures.** WONDER result HTML, CDC/NCHS web pages, literature snapshots,
   PDFs and browser or session artifacts stay local. Only ledgers and manifests are public: URL,
   query, UTC time, size, SHA-256, vintage and use conditions.

The check was run on 63 table groups; 49 contain suppressed cells. Four groups were disclosive and
were dropped, all in the 10-year age tables:

| Table | Construct | MMWR year | Why |
|---|---|---|---|
| `c1_ucd_heat_conus_year_age10` | C1 | 2018 | one suppressed cell (age 5–14) |
| `c1_ucd_heat_conus_year_age10` | C1 | 2024 | one suppressed cell (age 5–14) |
| `c2_mcd_heat_conus_year_age10` | C2 | 2018 | one suppressed cell (age 5–14) |
| `c2_mcd_heat_conus_year_age10` | C2 | 2024 | one suppressed cell (age 5–14) |

Result: `heat_coded_mortality_public.csv` has 1,823 of 1,871 rows and 0 disclosive groups
(`output/qc/public_disclosure_check.json`, test `tests/test_public_release.py`).

Cross-table checks (automated in `tests/test_public_release.py`, using only public files):

- **Pooled tables:** `heat_coded_age10_primary_years.csv`, `heat_coded_urbanization_2013_primary_years.csv`
  and `heat_coded_state_C2_primary_years.csv` pool the five primary years. Each is checked against
  the pooled national totals, and again for the years whose breakdown is not in the public file
  (2018 and 2024 for age), after subtracting the public per-year breakdowns. The dropped age 5–14
  cells of 2018 and 2024 form one group with k = 2 and are not disclosive.
- **Age strata in `strata_capture_metrics.csv`:** the <65 group has more than one suppressed cell
  and is not disclosive; ≥65 has no suppressed cells.
- **Other strata:** the metro/nonmetro and four-region C1/C2 totals come from cells with 0
  suppression and add up exactly to the national totals.
- **Pooled state, urbanization and UCD-chapter tables:** they add only sums of shown cells over the
  per-year groups, which already pass the check.

## Residual cross-query consideration (outside the export)

`weekly_allcause_state_public.csv` holds only cells that WONDER shows unsuppressed: every
state-week has 69 or more deaths, and none is suppressed. The export has no state-year all-cause
totals.

However, 41 state-years (29 in the primary years) have a suppressed "Week Not Available" row in
WONDER. That row is not in the export. Someone who runs a separate WONDER query for the state ×
MMWR-year all-cause total and subtracts the published weekly counts could recover that 1–9 count.
WONDER itself serves both of those results. The export adds no information to this: every weekly
count in it is a cell WONDER shows unsuppressed, and the state-year total is not in the export.
The risk therefore exists in WONDER with or without this release, but it is not zero, so it is
**not** claimed that every suppressed value is non-derivable from outside data.

The state-week U07.1 counts have this same weakness and 3,646 suppressed cells, so they are
removed from the public weekly table (sensitivity S7 therefore needs fresh WONDER queries, Part B
of the README). The weekly all-cause counts are needed to reproduce the primary model, so they are
kept, and this residual is stated here.

## Classification of every public candidate

| File | Class | Note |
|---|---|---|
| `data/raw/wonder/*.html` (51) | PRIVATE ONLY | raw WONDER result pages, including suppressed-cell markers and one invalid response |
| `data/raw/source_pages/*.html, *.txt` (22) | PRIVATE ONLY | CDC/WONDER page captures |
| `data/raw/literature/*.html, *.txt, *_europepmc.json` (11) | PRIVATE ONLY | literature snapshots |
| `data/raw/nchs_docs/*.pdf` (2), `data/raw/census/*.json` (1) | PRIVATE ONLY | public documents and a raw API dump, re-downloadable |
| `data/raw/nchs/*.zip`, `data/raw/gridmet/*.nc` | PRIVATE ONLY | large raw downloads, re-downloadable by script |
| `data/raw/*/*manifest*.json`, `data/raw/source_pages/wonder_D176_form_dump.json` | SAFE TO EXPORT | URL, time, size, SHA-256; the D176 form field list read by the query code |
| `data/metadata/*_ledger.json(l)` | SAFE TO EXPORT | query parameters and checksums, no counts |
| `data/processed/heat_coded_mortality.csv` | PRIVATE ONLY | full breakdowns, 4 disclosive groups |
| `data/processed/heat_coded_mortality_public.csv` | AGGREGATE ONLY | disclosive groups removed (rule 2) |
| `data/processed/weekly_allcause_state.csv` | PRIVATE ONLY | contains suppressed state-week U07.1 cells |
| `data/processed/weekly_allcause_state_public.csv` | AGGREGATE ONLY | all-cause state-week counts only, 0 suppressed; residual above |
| `data/processed/state_week_tmean.csv` | SAFE TO EXPORT | gridMET temperature, no mortality |
| `data/processed/state_day_tmean.csv` | PRIVATE ONLY (not tracked) | safe, but a large daily intermediate rebuilt by `make exposure` |
| `output/tables/capture_metrics.csv`, `model_summary.csv`, `model_exposure_response.csv`, `model_region_pooledmodel.csv`, `s10_coded_definition_sensitivity.csv` | SAFE TO EXPORT | national/regional model output; coded inputs are unsuppressed national totals |
| `output/tables/strata_capture_metrics.csv` | SAFE TO EXPORT | checked above |
| `output/tables/coding_hierarchy_nchs.csv`, `contributory_only_ucd_categories.csv` | SAFE TO EXPORT | national public-use microdata aggregates, no sub-national cells |
| `output/tables/heat_coded_conus_by_year.csv` | SAFE TO EXPORT | national totals, unsuppressed |
| `output/tables/heat_coded_age10_primary_years.csv`, `heat_coded_urbanization_2013_primary_years.csv`, `heat_coded_C2_by_ucd_chapter.csv`, `heat_coded_state_C2_primary_years.csv` | AGGREGATE ONLY | sums of shown cells plus counts of suppressed cells; checked above |
| `output/tables/heat_coded_state_year_suppression.csv`, `heat_coded_weekly_summer_concentration.csv` | SAFE TO EXPORT | suppression counts and shares of shown counts; no suppressed values and no bounds |
| `output/qc/*.json` | SAFE TO EXPORT | QC and gate results. `weekly_allcause_qc.json` gives each "Week Not Available" row only a status (0, 10+, suppressed), no count |
| `output/cache/*.pkl`, `docs/_WORKING_NOTES.md` | PRIVATE ONLY | local cache and notes |
| `scripts/*.py`, `tests/*.py`, `docs/*.md`, report, README, Makefile, requirements | SAFE TO EXPORT | contain no credentials (secret scan) |

Never in the export: state-year all-cause totals; values, estimates or bounds of suppressed cells;
code or worked examples that compute a suppressed residual. `tests/test_public_release.py` checks
these on every run.

Enforcement: `.github/workflows/sync_guard/heat-mortality-surveillance-capture/` (`allowlist.txt`,
`deny.txt`, `required.txt`) with `public_export.py filter|guard`. A file must match the allowlist
and must not match the deny list, which names the private tables above, raw formats and
credential, notes or manuscript patterns.
