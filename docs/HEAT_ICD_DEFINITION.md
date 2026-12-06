# Heat ICD-10 definition (fixed before any heat count was seen)

Reference standard: CDC/NCHS MMWR definition (Vaidyanathan et al., MMWR 2020;69(24):729–734,
doi:10.15585/mmwr.mm6924a1; capture `data/raw/literature/vaidyanathan2020_mmwr.txt`):
X30 (exposure to excessive natural heat), P81.0 (environmental hyperthermia of newborn) or
T67 (effects of heat and light) as underlying or contributing cause; records with W92
(excessive heat of man-made origin) anywhere excluded.

| Construct | Codes | Logic |
|---|---|---|
| C1 underlying | X30, P81.0 | UCD in set. T67 is a nature-of-injury (Chapter XIX) code and cannot be the underlying cause under ICD-10 selection rules, so it is not in the UCD set. |
| C2 any mention | X30, T67.0–T67.9, P81.0 | WONDER MCD "any of" the selected codes (record axis). A death is counted once regardless of how many heat codes appear (WONDER counts deaths, not mentions). |
| Overlap | C1 ⊆ C2 by construction | coding expansion = C2/C1 ≥ 1; checked as QC. |

W92 exclusion: WONDER MCD supports "any of"/"all of" selection but not exclusion, so the
primary C2 cannot drop W92 co-mentions. The size of this difference is measured nationally
from the NCHS public-use files (S10) and reported; it is not used to adjust counts.

Contributory-only deaths (C2 and not C1): underlying cause grouped into pre-specified broad
categories: cardiovascular I00–I59 & I70–I99; cerebrovascular I60–I69; respiratory J00–J99;
renal N00–N39; endocrine/metabolic E00–E90; external causes V01–Y98 (excluding X30) & U01–U03;
other (all remaining, incl. U07.1). Computed from NCHS public-use files (national, record level).

Codes are never imputed; deaths with no heat code are never re-labelled.
