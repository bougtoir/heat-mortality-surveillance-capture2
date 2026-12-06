# Heat mortality surveillance capture — gate report

**Verdict: GO** (F1–F6 pass; F7 stability fails). Applied mechanically to the rules frozen in
`docs/HEAT_MORTALITY_CAPTURE_PROTOCOL.md` (commit bd1724654, before any outcome data were
retrieved). Machine-readable: `output/qc/gate_verdict.json`.

C3 is **MODEL-BASED ATTRIBUTABLE MORTALITY**: an ecological, model-dependent estimate of
all-cause deaths statistically associated with hot weeks. It is not a gold standard and not
a count of individually missed, uncoded or misclassified deaths. The capture gap (C3 − C2) is
a difference between constructs, not a number of persons.

## 1. Data

| item | source | result |
|---|---|---|
| C1, C2 | CDC WONDER D176, residence, CONUS, MMWR years | no suppression at CONUS × year |
| weekly all-cause | WONDER D176, residence state × MMWR week | 17,885 state-weeks, 0 suppressed |
| exposure | gridMET tmmx/tmmn, county-population-weighted state weekly mean | 49 states, MMWR-aligned |
| coding hierarchy | NCHS public-use 2018–2024 (national) | C1 ⊂ C2 in every record |

Details: `docs/HEAT_CODED_MORTALITY_QC.md`, `docs/WEEKLY_ALL_CAUSE_MORTALITY_AUDIT.md`,
`docs/HEAT_MORTALITY_EXPOSURE_AUDIT.md`. Raw files and ledgers: `data/raw/`, `data/metadata/`.

## 2. Primary model (residence state × MMWR week, 2018, 2019, 2022–2024)

12,740 state-weeks; quasi-Poisson converged; dispersion 3.05. Minimum-mortality percentile
(searched P25–P95): P82. Lag 0–1 RR at P99 vs P82: 1.031 (95% CI 1.024–1.038).

## 3. Capture metrics, primary specification (CONUS)

| unit | C1 | C2 | C3 (95% CI) | C1/C3 | C2/C3 (95% CI) | C2/C1 | C3 − C2 (95% CI) |
|---|---|---|---|---|---|---|---|
| 2018 | 534 | 1,008 | 4,991 (3,678–6,369) | 0.107 | 0.202 (0.158–0.274) | 1.89 | 3,983 (2,670–5,361) |
| 2019 | 505 | 908 | 4,711 (3,460–6,029) | 0.107 | 0.193 (0.151–0.262) | 1.80 | 3,803 (2,552–5,121) |
| 2022 | 972 | 1,714 | 6,918 (5,236–8,690) | 0.140 | 0.248 (0.197–0.327) | 1.76 | 5,204 (3,522–6,976) |
| 2023 | 1,222 | 2,409 | 6,482 (4,939–8,117) | 0.189 | 0.372 (0.297–0.488) | 1.97 | 4,073 (2,530–5,708) |
| 2024 | 1,149 | 2,387 | 7,619 (5,846–9,494) | 0.151 | 0.313 (0.251–0.408) | 2.08 | 5,232 (3,459–7,107) |
| pooled | 4,382 | 8,426 | 30,721 (23,164–38,688) | 0.143 (0.113–0.189) | 0.274 (0.218–0.364) | 1.92 | 22,295 (14,738–30,262) |

## 4. Sensitivity analyses (pooled)

| spec | Pref | RR P99 (95% CI) | C3 (95% CI) | C2/C3 (95% CI) |
|---|---|---|---|---|
| primary | P82 | 1.031 (1.024–1.038) | 30,721 (23,164–38,688) | 0.274 (0.218–0.364) |
| S1 lag 0 | P78 | 1.027 (1.021–1.032) | 30,748 (22,951–38,595) | 0.274 (0.218–0.367) |
| S2 lag 0–2 | P83 | 1.033 (1.025–1.040) | 31,692 (23,239–40,072) | 0.266 (0.210–0.363) |
| S3 knots P25/50/75 | P79 | 1.027 (1.020–1.034) | 34,220 (24,695–44,540) | 0.246 (0.189–0.341) |
| S4 2 harmonics | P88 | 1.008 (1.004–1.013) | 6,576 (2,628–10,883) | 1.281 (0.774–3.206) |
| S4 4 harmonics | P82 | 1.016 (1.009–1.023) | 16,201 (7,825–25,067) | 0.520 (0.336–1.077) |
| S5 Pref = P75 | P75 | 1.026 (1.019–1.034) | 16,707 (5,552–28,128) | 0.504 (0.293–1.450) |
| S6 Pref = P90 | P90 | 1.024 (1.020–1.029) | 18,885 (15,312–22,034) | 0.446 (0.382–0.550) |
| S7 2018–2024, non-COVID outcome* | P84 | 1.018 (1.012–1.023) | 19,548 (12,307–26,441) | 0.572 (0.423–0.908) |
| S8 2018–2019 (2 years) | P84 | 1.019 (1.010–1.027) | 5,357 (2,258–8,476) | 0.358 (0.226–0.848) |
| S9 excl. 2022 (4 years) | P82 | 1.024 (1.018–1.029) | 18,703 (13,605–24,074) | 0.359 (0.279–0.493) |

*S7 excludes 3,646 state-weeks with suppressed U07.1 counts (not imputed); C1/C2 are all
seven years. S5/S6 change the reference (estimand) and are not part of the stability set.

S10 coded definitions (NCHS microdata, national calendar years; `s10_coded_definition_sensitivity.csv`):
X30-only, X30-or-T67 and W92-excluded definitions differ from C2 by at most 3–8% (X30 is on
93–97% of C2 records; W92 co-mention ≤ 4 deaths per year).

## 5. Gate criteria

| criterion | rule | result |
|---|---|---|
| F1 coding | C1, C2 unsuppressed for CONUS × each primary year; C2 ≥ C1 | PASS |
| F2 weekly data | ≥ 99% primary state-weeks unsuppressed | PASS (100%) |
| F3 model | converged, finite dispersion, RR P99 CI > 1 | PASS (1.024–1.038) |
| F4 burden | pooled C3 lower bound > 0 | PASS (23,164) |
| F5 gap | pooled C2/C3 upper bound < 1 | PASS (0.364) |
| F6 material | pooled C2/C3 ≤ 0.5 | PASS (0.274) |
| F7 stability | key set {S1, S2, S3, S4, S8, S9}: C3 lo > 0, C2/C3 hi < 1, max/min C2/C3 ≤ 2 | **FAIL** — S4 2 harmonics C2/C3 1.28 (hi 3.21), S4 4 harmonics hi 1.08; max/min 1.281/0.246 = 5.2 |
| F8 regional | C3 lo > 0 in ≥ 3 of 4 Census regions (region-specific fits) | PASS (4/4) — does not change the verdict because F7 fails |

STRONG GO needs F1–F8; GO needs F1–F6 → **GO**.

## 6. Strata (protocol §11; each stratum has its own model fit and its own coded counts)

| stratum | Pref | RR P99 (95% CI) | C3 (95% CI) | C1 | C2 | C2/C3 (95% CI) |
|---|---|---|---|---|---|---|
| age < 65 | P26 | 1.061 (1.043–1.079) | 52,072 (28,489–77,941) | 2,432 | 4,988 | 0.096 (0.064–0.175) |
| age ≥ 65 | P84 | 1.028 (1.021–1.035) | 19,317 (13,871–24,313) | 1,947 | 3,434 | 0.178 (0.141–0.248) |
| metro | P82 | 1.032 (1.025–1.039) | 25,803 (19,119–32,726) | 3,687 | 7,233 | 0.280 (0.221–0.378) |
| nonmetro | P82 | 1.026 (1.016–1.037) | 4,880 (2,591–7,355) | 695 | 1,193 | 0.244 (0.162–0.460) |
| Northeast | P86 | 1.030 (1.015–1.045) | 4,083 (1,595–6,625) | 183 | 344 | 0.084 (0.052–0.211) |
| Midwest | P84 | 1.028 (1.014–1.042) | 5,203 (2,036–8,080) | 427 | 732 | 0.141 (0.091–0.360) |
| South | P81 | 1.027 (1.017–1.037) | 12,553 (6,972–17,753) | 1,628 | 2,722 | 0.217 (0.153–0.390) |
| West | P76 | 1.038 (1.022–1.054) | 9,087 (4,793–13,705) | 2,144 | 4,628 | 0.509 (0.338–0.966) |

No stratum exceeded the 5% suppressed-coded-cell rule. Stratum C3 values come from separate
fits and are not additive. The age < 65 fit chose Pref = P26, near the lower end of the search
range, so "hot weather" covers most of the year in that stratum; its C3 and C2/C3 are not
interpretable as a heat burden and are reported only because the protocol requires it.
Nonmetro excluded 3 suppressed state-weeks (0.03%).

## 7. Interpretation and limits

- Under the primary specification, the heat-coded share of model-based attributable mortality
  is small: underlying-cause coding 14% and any-mention coding 27% of C3 (2018–2024 primary
  years). C2/C3 rose from about 0.20 (2018–2019) to 0.31–0.37 (2023–2024), mainly because C2
  more than doubled.
- C3 is highly sensitive to how seasonality is controlled: with 2 or 4 harmonics instead of 3,
  pooled C3 falls to 6,576 and 16,201 and C2/C3 rises to 1.28 and 0.52. The magnitude of the
  capture gap therefore is not identified robustly by this weekly design; this is why F7 fails.
- Any-mention coding nearly doubles underlying-cause coding (C2/C1 = 1.76–2.08) and the ratio
  grew over time. Contributory-only heat deaths have mostly external (non-X30) or
  cardiovascular underlying causes.
- Weekly state aggregation smooths short heat episodes; the exposure is population-weighted
  state means; residual seasonality and 2022 COVID residuals (dispersion 3.05 vs 1.7–1.8
  without 2022) can bias C3 in either direction.
- Not done: no claim of individual misclassification; no state-level capture comparison
  (40–52% of state-year coded cells suppressed); no tuning to published estimates.

## 8. What GO permits

Under the protocol, GO allows a capture-gap analysis with the instability reported as the
main caveat. It does not support a single robust "fraction captured" figure. The seasonality
dependence (S4) must be the central sensitivity result in any write-up. No manuscript concept
has been selected.

## Reproduction

`make all` (WONDER queries need the browser session at localhost:29229; 16 s between queries).
Scripts in `scripts/`; tables in `output/tables/`; QC and gate JSON in `output/qc/`.
