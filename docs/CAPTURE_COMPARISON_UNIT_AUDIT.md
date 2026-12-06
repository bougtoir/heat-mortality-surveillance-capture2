# Capture comparison-unit audit

| Requirement | C1/C2 coded counts | C3 model-based | Match |
|---|---|---|---|
| Population | U.S. residents, 48 states + DC residence filter (web UI) | same 49 residence jurisdictions | yes |
| Basis | residence | residence | yes |
| Time | MMWR year (sum of MMWR weeks) | sum of state-week AN over the same MMWR weeks | yes |
| Years | 2018, 2019, 2022–2024 | same | yes |
| Data vintage | D176, same vintage | D176 all-cause, same vintage | yes |
| Age/sex | all | all | yes |

Primary unit: CONUS × MMWR year and the pooled primary years. These cells are large
(nationally hundreds of heat deaths/yr reported in the literature), so suppression is not
expected; if any is suppressed the gate F1 fails rather than being imputed.
Not used as primary: state × week coded counts (mostly ≤9 → suppressed), national API
counts (include AK/HI, cannot be location-restricted). AK/HI are reported descriptively only.
Coded deaths are counted in all weeks of the year, not only hot weeks; a secondary metric
restricted to weeks above Tref is computed only if CONUS × week coded counts are unsuppressed
in ≥95% of weeks with Tmean above Tref.
