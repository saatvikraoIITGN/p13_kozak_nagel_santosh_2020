# Methodology

## Approach

The paper models the SDF as a linear combination of anomaly portfolio returns.
A prior that expected returns concentrate on high-variance principal components
leads to a ridge penalty on SDF coefficients, optionally combined with an L1
penalty so that the SDF is sparse in PC space. The penalty strength is set by
cross-validation. We port this estimator to Python, validate it on the authors'
own portfolio data (reference tier), then rerun it on portfolios we construct
from CRSP and Compustat (own-build tier).

## Implementation Notes

- Replication tolerances are fixed before results are computed
  (`src/replication_tolerances.py`) and compared with published values in
  `src/paper_values.py`.
- The extension compares a fixed kappa with a periodically re-estimated kappa in
  a walk-forward design that uses only information available before each
  evaluation period.
- Caveat: independent portfolio builds depend on data vintages and on how the
  paper's Internet Appendix defines each anomaly, so own-build tolerances are
  looser than reference tolerances.
