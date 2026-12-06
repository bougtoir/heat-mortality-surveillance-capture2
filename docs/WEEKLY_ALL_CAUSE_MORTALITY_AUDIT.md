# Weekly all-cause mortality audit (feasibility gate F2)

Source: CDC WONDER D176, all causes, residence state (48 + DC) × MMWR week, one query per
MMWR year 2018–2024 (web UI; API is national-only). Raw pages:
`data/raw/wonder/allcause_conus_state_mmwrweek_YYYY.html`; U07.1 underlying-cause pages
`covid_u071_ucd_conus_state_mmwrweek_YYYY.html` (2020–2024, S7 only). Ledger SHA-256 verified.
Processed: `data/processed/weekly_allcause_state.csv`; QC: `output/qc/weekly_allcause_qc.json`.
Script: `scripts/build_weekly_allcause.py`.

## Results

| item | value |
|---|---|
| states | 49 (48 contiguous + DC) |
| MMWR weeks | 52 per year; 53 in 2020 |
| state-weeks (2018–2024) | 17,885 |
| state-weeks, primary years | 12,740 |
| suppressed all-cause state-weeks | 0 (0.0%) |
| zero state-weeks | 0 |
| minimum weekly count | 69 |
| "Week Not Available" rows (deaths with unknown MMWR week) | 343 rows, 971 deaths over 7 years (41 rows suppressed); excluded from the weekly series, not redistributed |

CONUS deaths by MMWR year: 2018 2,807,055; 2019 2,829,661; 2020 3,416,543; 2021 3,430,564;
2022 3,250,055; 2023 3,063,582; 2024 3,036,094.

**F2 (≥ 99% of primary state-weeks unsuppressed): PASS (100%).**

## U07.1 (sensitivity S7 only)

Suppressed state-weeks (0–9 COVID-19 underlying deaths): 2020 295, 2021 287, 2022 572,
2023 1,083, 2024 1,409. In S7 the outcome all-cause − U07.1 cannot be formed for those
state-weeks; they are excluded (not set to 0, not imputed). S7 therefore uses a non-random
subset weighted towards large states and COVID waves and is interpreted with that caveat.

## Calendar alignment

Exposure weeks (`data/processed/state_week_tmean.csv`) end on Saturdays; MMWR week 1 ends
2018-01-06, 2019-01-05, 2022-01-08, 2023-01-07, 2024-01-06; 2020 week 53 ends 2021-01-02;
2024 week 52 ends 2024-12-28 — consistent with the CDC MMWR calendar. Each state has 417
exposure weeks (2017 W1 to 2024 W52), so lag 1–2 for 2018 W1 is available.

## Data vintage

All responses carry D176 vintage "November 21, 2026 as of November 29, 2026". The WONDER
D176 page labels 2018–2024 as final data. Values can change with later database updates.
