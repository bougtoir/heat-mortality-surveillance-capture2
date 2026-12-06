# Heat exposure audit (literature + data; fixed before modelling)

Sources (Europe PMC records saved in `data/raw/literature/*_europepmc.json`):
- Anderson & Bell 2009, Epidemiology (doi:10.1097/EDE.0b013e318190ee08): heat effect strongest at
  short lag (mean of lag 0–1 days); relative (percentile) temperature metrics are more
  homogeneous across communities than absolute temperature.
- Anderson & Bell 2011, EHP (doi:10.1289/ehp.1002313): heat wave = ≥2 days ≥ community P95 (May–Sep);
  heat-wave mortality +3.7%, intensity and timing matter.
- Gasparrini et al. 2015, Lancet (doi:10.1016/S0140-6736(14)62114-0): attributable heat deaths
  defined above the minimum-mortality temperature, using a non-linear exposure–response.
- Weinberger et al. 2020, Environ Epidemiol (doi:10.1097/EE9.0000000000000096): same approach in 297
  U.S. counties, ~5,608 heat-attributable deaths/yr (1997–2006), "substantially larger than
  previously reported". This is the closest prior estimate; the current project differs by
  using national residence-state weekly data, a fixed coding definition, and explicit
  construct comparison. Its value is not a target for tuning.
- Khatana et al. 2022, Circulation (doi:10.1161/CIRCULATIONAHA.122.060746): county-month count of
  extreme heat-index days; monthly resolution.
- Vaidyanathan et al. 2020 MMWR and Howard et al. 2024 JAMA (doi:10.1001/jama.2024.16386): coded
  heat deaths (JAMA full text blocked by Cloudflare; metadata only).

Candidate comparison for a weekly state model:

| Candidate | Fits weekly data | Captures full exposure–response | Basis for attributable burden | Decision |
|---|---|---|---|---|
| Weekly mean temperature (non-linear, relative scale) | yes, exact MMWR week | yes | standard MMT-referenced attributable fraction (Gasparrini 2015, Weinberger 2020) | **primary** |
| Heat-wave days per week (≥2 d ≥ P95) | yes | no — only extreme tail; zero most weeks | burden limited to heat-wave days, excludes moderate heat | secondary descriptive only |
| Cumulative exceedance above local threshold | yes | partial; threshold choice drives burden | threshold-dependent | not used |

Data: gridMET tmmx/tmmn daily 4-km, 2017–2024 (`data/metadata/gridmet_ledger.json`;
2017–2022 read-only references to `heat_accidents_mortality/data/raw/gridmet/` with SHA-256,
2023–2024 downloaded by this project). NLDAS-2 holdings cover only 29 Apr–3 Oct and are not
used because the weekly model needs all weeks to fit seasonality. Population weights: 2020
Decennial Census county population. Reused geography: `cb_2018_us_county_500k.zip`
(read-only reference, SHA-256 recorded).
