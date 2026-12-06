# Suppression handling protocol

- WONDER D176 suppresses sub-national death counts 0–9 ("Suppressed"); national counts are not
  suppressed. Rates are flagged unreliable for <20 deaths.
- Queries request `O_show_suppressed=true` and `O_show_zeros=true` so suppressed and zero rows
  are visible and distinguishable.
- Storage: suppressed cells are kept as the string `suppressed` with numeric field missing;
  never 0, never imputed, never recovered by subtracting from totals or overlapping queries.
- Use: a metric is computed only from cells with no suppression; any stratum/comparison unit
  containing suppressed cells is either reported as "not estimable" or (for state-level
  descriptive maps) shown with suppressed cells marked.
- Weekly model: state-weeks with suppressed all-cause counts are excluded and counted (F2).
- Public outputs: no sub-national count 0–9 and no rate based on it is published; raw WONDER
  responses stay in the working repository and are not copied to a public mirror.
