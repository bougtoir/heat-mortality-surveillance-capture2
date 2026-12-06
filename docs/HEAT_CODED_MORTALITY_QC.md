# Heat-coded mortality QC (C1, C2)

Source: CDC WONDER D176, residence geography, CONUS (48 states + DC), MMWR years 2018–2024,
retrieved 2026-12-06 (ledger `data/metadata/wonder_acquisition_ledger.jsonl`, SHA-256 verified).
Coding hierarchy: NCHS public-use multiple-cause files 2018–2024 (national, U.S. residents,
calendar year, includes AK/HI; ledger `data/metadata/nchs_public_use_ledger.json`).
Processed table: `data/processed/heat_coded_mortality.csv` (suppressed cells kept as
`suppressed=True`, deaths empty). Scripts: `build_heat_coded_mortality.py`, `heat_coded_qc.py`,
`coding_hierarchy.py`. Tables in `output/tables/heat_coded_*.csv`, `coding_hierarchy_nchs.csv`,
`contributory_only_ucd_categories.csv`.

Definitions (frozen, `HEAT_ICD_DEFINITION.md`): C1 = underlying cause X30 or P81.0;
C2 = any record-axis mention of X30, T67.0–T67.9 or P81.0.

## 1. CONUS totals by MMWR year (no suppression)

| MMWR year | C1 underlying | C2 any mention | C2/C1 | contributory only (C2−C1) |
|---|---|---|---|---|
| 2018 | 534 | 1,008 | 1.89 | 474 |
| 2019 | 505 | 908 | 1.80 | 403 |
| 2020 | 668 | 1,151 | 1.72 | 483 |
| 2021 | 937 | 1,601 | 1.71 | 664 |
| 2022 | 972 | 1,714 | 1.76 | 742 |
| 2023 | 1,222 | 2,409 | 1.97 | 1,187 |
| 2024 | 1,149 | 2,387 | 2.08 | 1,238 |
| Total | 5,987 | 11,178 | 1.87 | 5,191 |

Primary years (2018, 2019, 2022, 2023, 2024): C1 = 4,382, C2 = 8,426.
C2 ≥ C1 in every year (C1 ⊂ C2 confirmed record-by-record in NCHS microdata: 0 C1 records
lack a C2 code). C2 more than doubled between 2018–2019 and 2023–2024.

## 2. Reconciliation with NCHS microdata (national, calendar year)

| year | microdata C1 | WONDER C1 (CONUS, MMWR yr) | microdata C2 | WONDER C2 |
|---|---|---|---|---|
| 2018 | 535 | 534 | 1,012 | 1,008 |
| 2019 | 505 | 505 | 911 | 908 |
| 2022 | 977 | 972 | 1,719 | 1,714 |
| 2023 | 1,226 | 1,222 | 2,415 | 2,409 |
| 2024 | 1,151 | 1,149 | 2,394 | 2,387 |

Differences (≤ 7 deaths) are consistent with AK/HI and calendar vs MMWR year; WONDER's
criteria text displays the C1 filter as "X30 through P81.0" but the counts confirm the
two-code selection.

## 3. Suppression

- CONUS × MMWR year, CONUS × year × urbanization: 0 suppressed.
- CONUS × MMWR week: 163/372 (C1) and 189/372 (C2) weeks suppressed (mostly cool-season weeks).
- State × year (CONUS rows only; WONDER returned AK/HI when grouped by state, removed in
  processing): 177/343 (51.6%) C1 and 140/343 (40.8%) C2 cells suppressed.
  → State-level capture comparisons are not reliable and are not made (protocol, suppression
  handling). Weekly coded counts are used only descriptively.
- Age (10-year groups) × year: suppressed cells only in groups 5–14 years, <1 year, not stated.
- C2 by UCD chapter × year: suppressed in small chapters only.

## 4. Summer concentration (MMWR weeks 22–39)

Share of the national year total in shown (unsuppressed) summer weeks; suppressed weeks are not
imputed or bounded. Shown summer share of C1: 0.84–0.93 per year; of C2: 0.87–0.93 per year
(`heat_coded_weekly_summer_concentration.csv`).

## 5. Age, urbanization, geography (primary years pooled, known counts)

- Age: C2 peaks at 55–64 (1,649) and 65–74 (1,673); 45–54 1,221; 85+ 551. NCHS microdata:
  C2 aged ≥ 65 is 37–43% per year.
- Urbanization (2013 NCHS): Large central metro C2 4,034 of 8,426 (48%); nonmetro
  (micropolitan + noncore) 1,193 (14%).
- States (C2, known): Arizona 2,575, Texas 1,070, Nevada 977, California 675, Florida 255,
  Louisiana 210. Arizona alone holds 31% of primary-year C2.

## 6. Coding hierarchy (NCHS microdata, national)

| year | C2 | X30 | T67 | P81.0 | T67 without X30 | W92 co-mention | C2 excl. W92 |
|---|---|---|---|---|---|---|---|
| 2018 | 1,012 | 943 | 1,002 | 0 | 69 | 4 | 1,008 |
| 2019 | 911 | 843 | 897 | 0 | 68 | 3 | 908 |
| 2020 | 1,156 | 1,088 | 1,142 | 0 | 68 | 3 | 1,153 |
| 2021 | 1,602 | 1,530 | 1,580 | 1 | 71 | 2 | 1,600 |
| 2022 | 1,719 | 1,671 | 1,711 | 0 | 48 | 2 | 1,717 |
| 2023 | 2,415 | 2,337 | 2,403 | 0 | 78 | 4 | 2,411 |
| 2024 | 2,394 | 2,289 | 2,384 | 0 | 105 | 3 | 2,391 |

X30 appears on 93–97% of C2 records; T67 nearly always accompanies X30. The W92 (man-made heat)
exclusion changes C2 by ≤ 4 deaths per year. P81.0 is negligible.

## 7. Underlying cause of contributory-only heat deaths (C2 not C1; NCHS microdata)

| category | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| external causes (non-X30) | 215 | 206 | 263 | 342 | 376 | 659 | 675 |
| cardiovascular | 194 | 152 | 155 | 229 | 249 | 405 | 414 |
| endocrine/metabolic | 16 | 13 | 21 | 18 | 30 | 35 | 45 |
| respiratory | 14 | 5 | 4 | 13 | 19 | 16 | 27 |
| cerebrovascular | 7 | 4 | 2 | 3 | 7 | 3 | 6 |
| renal | 4 | 0 | 2 | 3 | 1 | 2 | 5 |
| other | 27 | 26 | 37 | 56 | 60 | 69 | 71 |

Detailed 3-character UCDs are in `contributory_only_ucd_categories.csv` (`__ucd_` rows). WONDER
C2 by UCD chapter (CONUS, all years): external causes 8,710, circulatory 1,829, mental and
behavioural 186, endocrine 177, respiratory 89.

## 8. Missing state/month

No CONUS state is absent from WONDER output; every state-year row is either a count or
`Suppressed`. MMWR weeks 1–52 (53 in 2020) are present for every year at CONUS level.
Exact dates are not available and were not reconstructed.
