# Goals

## Objectives

- Port the Kozak, Nagel, and Santosh (2020) shrinkage estimator from MATLAB to
  tested Python and show that it reproduces the published numbers.
- Build the 50 anomaly portfolios (and interaction portfolios) from CRSP and
  Compustat and validate them against independent sources.
- Replicate Table 1, Table 3, the cross-validated shrinkage path, and Table 4.
- Update the analysis through the most recent data and report whether the
  withheld-sample (2005-2017) result still holds.
- Extension: test whether periodically re-estimating the shrinkage parameter
  beats a fixed one out of sample, with a focus on the COVID-19 period.

## Success Criteria

- Replication output matches the paper within tolerances fixed before results
  were seen (`src/replication_tolerances.py`).
- Data validation checks pass with tolerances fixed in advance.
- The whole pipeline runs from a clean clone with `doit`.
- The fixed-versus-rolling comparison is delivered as agreed in the README.
