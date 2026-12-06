# Heat mortality surveillance capture — pre-specified protocol

Status: FROZEN before any heat-coded death count, any weekly all-cause series beyond one
feasibility probe, and any weather–mortality model was produced. Later changes go to the
amendment log at the end with date and reason, and never overwrite the original text.

Disclosed pre-freeze contact with outcome data: one feasibility probe of all-cause deaths by
residence state × MMWR week for 2019 (`data/raw/wonder/probe_ui_allcause_state_mmwrweek_2019.html`)
and one national all-cause total for MMWR year 2019 (API test). Both were used only to confirm
that the query paths return data; no heat-coded count was seen. Published figures cited in
`docs/HEAT_MORTALITY_EXPOSURE_AUDIT.md` (e.g. Vaidyanathan 2020; Weinberger 2020) are known
from the literature and are not tuning targets.

## 1. Primary question

How much of the all-cause mortality statistically associated with hot weather in the
contiguous U.S. is explicitly captured as heat-related mortality on death certificates?

## 2. Three constructs (never interchangeable)

| Construct | Definition | Source |
|---|---|---|
| C1 Underlying-coded heat deaths | Underlying cause in {X30, P81.0} | CDC WONDER D176 (UCD) |
| C2 Any-mention heat deaths | Any of the up-to-20 multiple causes (record axis, as coded by WONDER MCD) in {X30, T67.0–T67.9, P81.0} | CDC WONDER D176 (MCD) |
| C3 Model-based attributable mortality (MODEL-BASED ATTRIBUTABLE MORTALITY) | Ecological estimate of all-cause deaths attributable to weekly temperatures above the reference temperature, from §7 | WONDER D176 all-cause + gridMET |

C3 is not a gold standard, not a count of individual heat deaths, and its difference from
C1/C2 is a *capture gap*, never "missed", "uncoded" or "misclassified" deaths.
Full ICD rationale: `docs/HEAT_ICD_DEFINITION.md`.

## 3. Data source and study years

- Single mortality source: CDC WONDER "Provisional Mortality Statistics, 2018 through Last
  Week" (D176). For completed years it contains the final NCHS records (2018–2024 final per
  the WONDER notes); 2025–2026 are provisional and are **excluded**. Vintage string is stored
  in every raw response and in `data/metadata/wonder_acquisition_ledger.jsonl`.
- Geography basis: **residence** state for every construct (deaths and rates by residence;
  WONDER does not provide rates by occurrence). Occurrence fields are not used.
- Study years: MMWR years 2018–2024 (overlap of final multiple-cause data in D176 and
  gridMET daily temperature; gridMET 2017 used only for the lag-1 week of 2018-W01).
- COVID-19 handling (primary): MMWR years 2020 and 2021 are excluded from model fitting and
  from all capture metrics. Primary analysis years = 2018, 2019, 2022, 2023, 2024.
- Geography: 48 contiguous states + DC (gridMET does not cover AK/HI). Every coded count used
  in a capture metric is queried with the same 49-jurisdiction residence filter.
- Supplementary sources (not primary): NCHS public-use multiple-cause files (national
  record-level, month only, no state/county) for the coding hierarchy, W92 co-mention check
  and reconciliation with WONDER.

## 4. Temporal resolution

- Model: residence state × MMWR week (Sunday–Saturday), all-cause deaths, unsuppressed
  in the probe. Weeks crossing calendar years are kept on their MMWR year. Week 53 kept.
- Exact dates of death are NOT available and are never reconstructed (month + weekday is not
  used to infer dates).
- Capture comparison unit: CONUS (49 jurisdictions) × MMWR year, and the pooled primary
  years. See `docs/CAPTURE_COMPARISON_UNIT_AUDIT.md`.

## 5. Heat exposure (single primary metric)

Weekly mean of daily mean temperature, Tmean = (tmmx + tmmn)/2 from gridMET, averaged over
the 7 days of the MMWR week, population-weighted to the state:
county value = mean of gridMET cells whose centres fall in the county polygon (cb_2018 500k;
nearest cell to the county's polygon centroid if no centre falls inside); state value =
county values weighted by 2020 Decennial Census county population (P1_001N, fixed weights).
Rationale and literature audit: `docs/HEAT_MORTALITY_EXPOSURE_AUDIT.md`. Seasonal anomaly is
not used as the exposure.

## 6. Hot weather and reference temperature

- Exposure scale for the pooled model: state-specific percentile of the weekly Tmean
  distribution over all weeks of 2018–2024 (relative scale).
- Reference temperature (Tref): minimum-mortality percentile (MMP) of the pooled overall
  (lag 0 + lag 1) curve, searched on a 1-percentile grid in [P25, P95].
- Hot weather = weeks with Tmean above Tref. Extreme heat (secondary) = weeks above P97.5.

## 7. Main model

Quasi-Poisson GLM on state-week all-cause deaths Y_sw (primary years only):

log E[Y_sw] = state×MMWR-year fixed effects
            + state-specific Fourier seasonality (3 harmonics of week-of-year, 52.18-week period)
            + f(P_sw) + g(P_s,w−1)

f, g = natural cubic splines of the state percentile of weekly Tmean at lag 0 and lag 1 week,
internal knots at P10, P50, P90, boundary knots P0/P100. State×year fixed effects absorb
population size and long-term trend, so no separate offset is used (population offset would
be collinear). Dispersion is estimated by Pearson χ²/df.

Attributable deaths (C3), per state-week:
AN_sw = Y_sw × (1 − exp(−Δ_sw)), Δ_sw = [f(P_sw) − f(Pref)]·1(P_sw > Pref)
                                         + [g(P_s,w−1) − g(Pref)]·1(P_s,w−1 > Pref).
Negative Δ contributions are kept (no truncation) so displacement is not hidden.
Uncertainty: 1,000 Monte Carlo draws from N(β̂, V̂) of the spline coefficients (V̂ scaled by
dispersion); empirical 2.5/97.5 percentiles. Tref is fixed at the point estimate in draws.

## 8. Capture metrics

For CONUS × MMWR year and pooled primary years:
- explicit coding fraction (underlying) = C1 / C3
- surveillance capture fraction (any mention) = C2 / C3
- coding expansion = C2 / C1
- capture gap = C3 − C2 (a statistical difference between constructs, not a count of persons)
CIs for fractions and gap from the same 1,000 draws (C1, C2 treated as fixed counts).

## 9. Suppression

`docs/SUPPRESSION_HANDLING_PROTOCOL.md`. Suppressed cells are stored as `suppressed`, never 0,
never imputed, never back-calculated from totals.

## 10. Sensitivity analyses (pre-specified)

S1 lag 0 only; S2 lag 0–2 weeks; S3 spline knots P25/P50/P75 (alt df); S4 Fourier 2 and 4
harmonics; S5 Tref fixed at P75; S6 Tref fixed at P90; S7 all years 2018–2024 with outcome =
all-cause minus underlying U07.1 deaths; S8 2018–2019 only; S9 exclude 2022;
S10 coded definitions: C2 restricted to X30 only; C2 = X30 or T67 without P81.0;
C2 excluding records that also mention W92 (national, NCHS microdata).
Key stability set for the gate = {S1, S2, S3, S4, S8, S9}. S5/S6 change the estimand
(reference) and are reported but not used for stability.

## 11. Strata (only after the primary gate is GO or STRONG GO)

Age (<65, ≥65), residence urbanization (2013 NCHS: metro = categories 1–4, nonmetro = 5–6),
Census region. Each stratum gets its own model fit and its own coded counts queried with the
same filters; strata with >5% suppressed coded cells in the comparison unit are not reported.

## 12. Gate rules (applied mechanically)

Feasibility criteria:
- F1 coding: C1 and C2 for CONUS × each primary year obtained unsuppressed, C2 ≥ C1 every year.
- F2 weekly data: ≥ 99% of state-weeks in primary years have an unsuppressed all-cause count.
- F3 model: GLM converges; dispersion finite; pooled lag-0+1 RR at P99 vs Pref has 95% CI > 1.
- F4 burden: pooled primary-years C3 95% CI lower bound > 0.
- F5 gap: pooled capture fraction C2/C3 upper 95% bound < 1.
- F6 material: pooled C2/C3 point estimate ≤ 0.5.
- F7 stability: in every key sensitivity analysis C3 lower bound > 0 and C2/C3 upper bound < 1,
  and the ratio max/min of C2/C3 point estimates across primary + key sensitivities ≤ 2.
- F8 regional precision: C3 lower bound > 0 in ≥ 3 of 4 Census regions (after gate, for STRONG GO only).

Verdicts:
- STRONG GO: F1–F8 all pass.
- GO: F1–F6 pass; F7 or F8 fails.
- PARTIAL GO: F1–F2 pass and F3, F4, F5 or F6 fails (coding-hierarchy manuscript only).
- NO-GO: F1 or F2 fails, or the model does not converge, or construct comparability fails.

## Amendment log

(none)
