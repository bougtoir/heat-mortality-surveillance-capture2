# Mortality temporal-resolution audit

| Source | Finest time unit | Exact date | Week | Month | Notes |
|---|---|---|---|---|---|
| WONDER D176 | MMWR week (Sun–Sat) by residence state | no | yes (`D176.V100-level2`) | yes (`D176.V1-level2`) | week and month cannot be grouped together; weeks can cross calendar years |
| WONDER final MCD/UCD | month | no | no | yes | |
| NCHS public-use | month + day of week | no | no | yes | month+weekday does not identify a date; not used to reconstruct dates |
| data.cdc.gov weekly | MMWR week, occurrence | no | yes | no | not used (occurrence, no heat codes) |

Decision: the defensible common unit for weather–mortality modelling is **residence state ×
MMWR week** (D176). gridMET daily data are averaged over exactly the same Sunday–Saturday
days, so the exposure and outcome windows match without any date reconstruction.
Feasibility probe (2019, all-cause, state × week) returned unsuppressed weekly counts.
Weekly aggregation attenuates within-week heat peaks and short lags relative to daily
models; this is an acknowledged limitation and is the reason lag 0–1 week is used and lag
0–2 is a sensitivity analysis.
