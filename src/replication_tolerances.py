"""Tolerances for comparing our replication output with the paper's values.

These tolerances are fixed BEFORE any results are computed (course rubric:
"The tolerance must be fixed before seeing results, not after"). Changing a
tolerance after results exist requires a PR that explains why the change is
not motivated by a failing comparison. If a cell cannot be matched, record it
as a known gap in the report instead of widening the tolerance.

Two tiers
---------
REFERENCE: our Python estimator run on the portfolio returns Kozak posts
    (serhiykozak.com/data). Inputs should be (nearly) the authors' own, so
    differences come only from our code and from rounding in the paper. This
    tier is how we show the Python port reproduces the original numbers.

OWN_BUILD: our estimator run on portfolios we construct from raw CRSP and
    Compustat. Differences also come from data vintages (CRSP and Compustat
    are revised over time), anomaly definitions in Internet Appendix D that
    leave room for interpretation, and filter details. Tolerances are looser
    and are set relative to the statistical precision the paper reports.

Reasoning for each tolerance is given next to it.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tolerances:
    """Tolerances for one comparison tier.

    Attributes
    ----------
    coef_abs
        Max |b_ours - b_paper| for SDF coefficients (Tables 1 and 3).
    tstat_abs
        Max | |t|_ours - |t|_paper | for absolute t-statistics.
    require_coef_sign
        Coefficient signs must match the paper.
    top_factor_overlap
        Min number of the paper's 11 listed factors (Tables 1 and 3) that must
        also appear among our 11 largest-|t| factors.
    log_kappa_abs
        Max |log(kappa_ours) - log(kappa_paper)| for the CV-optimal kappa.
        Kappa is chosen on a log grid, so the error is measured in logs.
    oos_r2_abs
        Max absolute difference for OOS R^2 values read off figures.
    alpha_abs_in_paper_se
        Max |alpha_ours - alpha_paper| for Table 4, in units of the paper's
        own standard error for that cell.
    alpha_se_rel
        Max relative difference |se_ours / se_paper - 1| for Table 4 SEs.
    sparsity_share_abs
        Max |share_ours - share_paper| for the Fig. 4b statement that a
        two-PC SDF captures "roughly two-thirds" of the maximal OOS R^2
        (share = OOS R^2 of the best n-factor model / maximum over all n).
    near_max_share_min
        Min share of the maximal OOS R^2 that a ten-PC SDF must reach for the
        paper's "nearly maximal" statement (Fig. 4b) to count as replicated.
    """

    coef_abs: float
    tstat_abs: float
    require_coef_sign: bool
    top_factor_overlap: int
    log_kappa_abs: float
    oos_r2_abs: float
    alpha_abs_in_paper_se: float
    alpha_se_rel: float
    sparsity_share_abs: float
    near_max_share_min: float


REFERENCE = Tolerances(
    # Paper rounds b to 2 decimals (max rounding error 0.005). Allow a few
    # rounding units for numerical differences (eigen-solver, CV fold edges).
    coef_abs=0.03,
    # Same reasoning for t-statistics, which are also printed to 2 decimals.
    tstat_abs=0.10,
    require_coef_sign=True,
    # Same inputs and estimator: the top-11 lists should essentially match.
    # Allow ties near the cutoff (e.g., Table 1a rows 8-10 all have |t|=0.95).
    top_factor_overlap=10,
    # log(1.10): within 10% of the paper's kappa, about one step of a fine
    # log grid. The paper only states kappa to 1-2 significant digits.
    log_kappa_abs=0.0953,
    # Figure-read values are uncertain to roughly +/-0.02 by eye.
    oos_r2_abs=0.03,
    # Same data and method: alphas should match to a small fraction of
    # their sampling error.
    alpha_abs_in_paper_se=0.10,
    alpha_se_rel=0.05,
    # "Roughly two-thirds" is a qualitative statement read off a figure; on the
    # authors' own data we allow +/-0.15 around 2/3 (a share between about
    # 0.52 and 0.82), about the same slack as the +/-0.03 allowed on the
    # underlying R^2 values relative to a peak of 0.24.
    sparsity_share_abs=0.15,
    # "Nearly maximal": at least 85% of the maximum.
    near_max_share_min=0.85,
)


OWN_BUILD = Tolerances(
    # Paper's SEs on Table 1a coefficients are ~0.25 (b / t ~ 0.25). Allow
    # roughly half a standard error of difference from data construction.
    coef_abs=0.15,
    # Half a unit of t: differences smaller than this are not economically
    # or statistically meaningful given the paper's reported precision.
    tstat_abs=0.50,
    require_coef_sign=True,
    # Independent data build: require a majority (6 of 11) of the paper's
    # largest factors to also be among ours. PC tables are compared the same
    # way using PC numbers.
    top_factor_overlap=6,
    # log(1.5): within a factor of 1.5 of the paper's kappa. The OOS R^2
    # curve is flat near its peak (Fig. 4a), so the argmax moves easily.
    log_kappa_abs=0.4055,
    # The CV estimator's own 1-s.e. band in Fig. 4a is about +/-0.07.
    oos_r2_abs=0.07,
    # Within one of the paper's standard errors: a difference smaller than
    # the paper's own sampling uncertainty is consistent with replication.
    alpha_abs_in_paper_se=1.0,
    # SEs depend mainly on residual volatility and sample length, which our
    # build should match closely.
    alpha_se_rel=0.25,
    # Independent build: the sparsity curves depend on portfolio construction,
    # so allow a wider band around two-thirds and a lower "nearly maximal" bar.
    sparsity_share_abs=0.25,
    near_max_share_min=0.75,
)
