"""Published numbers from Kozak, Nagel, and Santosh (2020), "Shrinking the
cross-section," Journal of Financial Economics 135(2), 271-292.

DATA ONLY. This module holds the paper's reported values so that replication
tests can compare our output against them. It contains no computation and must
not import any project code.

Source: the published JFE version (doi:10.1016/j.jfineco.2019.06.008). The
May 2019 working paper reports identical values for every table below.

    ######################################################################
    ## TRANSCRIPTION HAZARD
    ## Every value here was typed by hand from the PDF. A typo silently
    ## turns into a "replication failure" (or worse, a false pass).
    ## - Do not edit a value without re-checking it against the PDF and
    ##   noting the page in the commit message.
    ## - test_paper_values.py runs internal-consistency checks (sort order,
    ##   row counts, identities the paper implies) that catch many typos,
    ##   but not all of them. A second group member must verify every value
    ##   against the PDF before this module is merged.
    ######################################################################

Conventions
-----------
- t-statistics are reported by the paper as absolute values (Table 1 caption:
  "absolute t-statistics"); they are stored as non-negative floats.
- Rows are stored in the paper's order, which is descending |t|.
- Table 4 alphas and standard errors are annualized, in percent.
- Values read off figures (FIGURE_VALUES) are approximate by nature and are
  flagged as such; they are not exact transcriptions.
"""

########################################################################
## Table 1. Largest SDF factors (50 anomaly portfolios)
## Daily, Nov 1973 - Dec 2017. Coefficients and absolute t-statistics at
## the cross-validated optimal kappa (L2 penalty only). JFE p. 283.
########################################################################

# Panel (a): raw 50 anomaly portfolios. (paper label, b, |t|)
TABLE_1A = [
    ("Industry rel. rev. (L.V.)", -0.88, 3.53),
    ("Ind. mom-reversals", 0.48, 1.94),
    ("Industry rel. reversals", -0.43, 1.70),
    ("Seasonality", 0.32, 1.29),
    ("Earnings surprises", 0.32, 1.29),
    ("Value-profitablity", 0.30, 1.18),  # sic: "profitablity" in the paper
    ("Return on market equity", 0.30, 1.18),
    ("Investment/Assets", -0.24, 0.95),
    ("Return on equity", 0.24, 0.95),
    ("Composite issuance", -0.24, 0.95),
    ("Momentum (12m)", 0.23, 0.91),
]

# Panel (b): PCs of the 50 anomaly portfolios. (PC number, b, |t|)
TABLE_1B = [
    (4, 1.01, 4.25),
    (1, -0.54, 3.08),
    (2, -0.56, 2.65),
    (9, -0.63, 2.51),
    (15, 0.32, 1.27),
    (17, -0.30, 1.18),
    (6, -0.29, 1.18),
    (11, -0.19, 0.74),
    (13, -0.17, 0.65),
    (23, 0.15, 0.56),
    (7, 0.14, 0.56),
]

########################################################################
## Table 3. Largest SDF factors (models with interactions)
## Two-fold CV. Coefficients and absolute t-statistics at the
## cross-validated optimal kappa (L2 penalty only). JFE p. 289.
########################################################################

# Panel (a): PCs of 1,375 interaction/power portfolios of the 50 anomaly
# characteristics. Daily, Feb 1974 - Dec 2017. (PC number, b, |t|)
TABLE_3A = [
    (1, -0.24, 3.82),
    (2, 0.27, 3.22),
    (18, 0.24, 1.95),
    (17, 0.24, 1.95),
    (19, -0.23, 1.87),
    (41, 0.23, 1.79),
    (34, 0.22, 1.78),
    (26, -0.20, 1.59),
    (60, 0.20, 1.57),
    (10, -0.18, 1.57),
    (56, -0.20, 1.55),
]

# Panel (b): PCs of 3,400 interaction/power portfolios of the 80 WFR
# characteristics. Daily, Sep 1968 - Dec 2017. (PC number, b, |t|)
TABLE_3B = [
    (1, -0.11, 2.89),
    (5, -0.14, 1.97),
    (2, -0.08, 1.49),
    (21, -0.13, 1.46),
    (6, 0.11, 1.39),
    (50, 0.11, 1.27),
    (84, -0.09, 1.02),
    (7, -0.07, 0.97),
    (105, 0.08, 0.87),
    (108, -0.08, 0.86),
    (114, -0.08, 0.85),
]

########################################################################
## Table 4. MVE portfolio's annualized OOS alpha in the withheld sample
## (2005-2017), %. Estimation (betas, kappa, b) uses pre-2005 data only.
## MVE returns scaled to the market's standard deviation. JFE p. 290.
########################################################################

TABLE_4_BENCHMARKS = ["CAPM", "FF 6-factor", "Char.-sparse", "PC-sparse"]

# {SDF factor set: {benchmark: (alpha %, standard error %)}}
TABLE_4 = {
    "50 anomaly portfolios": {
        "CAPM": (12.35, 5.26),
        "FF 6-factor": (8.71, 4.94),
        "Char.-sparse": (9.55, 3.95),
        "PC-sparse": (4.60, 2.22),
    },
    "80 WFR portfolios": {
        "CAPM": (20.05, 5.26),
        "FF 6-factor": (19.77, 5.29),
        "Char.-sparse": (17.08, 5.05),
        "PC-sparse": (3.63, 2.93),
    },
    "1,375 interactions of anomalies": {
        "CAPM": (25.00, 5.26),
        "FF 6-factor": (22.79, 5.18),
        "Char.-sparse": (21.68, 5.03),
        "PC-sparse": (12.41, 3.26),
    },
}

########################################################################
## Values stated in the text or read off figures
########################################################################

# Cross-validated optimal kappa (root expected max squared Sharpe ratio
# under the prior), L2 penalty only, as stated in the text.
OPTIMAL_KAPPA = {
    "FF25": 0.23,  # Section 4.1, Fig. 2a: "maximized for kappa ~ 0.23"
    "50 anomaly portfolios": 0.30,  # Section 4.2.1, Fig. 4a: "kappa ~ 0.30"
    "80 WFR portfolios": 1.0,  # Section 4.2.2, Fig. 6a: "kappa ~ 1"
}

# APPROXIMATE: read off figures, not printed as numbers in the paper.
FIGURE_VALUES = {
    # Figure 2: approximate heights of the curves and marker in Section 4.1.
    "fig2a_peak_oos_r2": 0.45,
    "fig2b_one_portfolio_oos_r2": 0.12,
    "fig2b_two_portfolio_oos_r2": 0.38,
    "fig2b_one_pc_oos_r2": 0.44,
    "fig2b_two_pc_oos_r2": 0.44,
    "fig2b_ff_benchmark_oos_r2": 0.42,
    # Fig. 4a: peak of the solid OOS CV R^2 curve (50 anomalies, L2 only).
    # The text (Section 4.2.1) says "the 30% R^2 delivered by our method",
    # but the plotted curve peaks near 0.24; ~0.30 is the upper 1-s.e. band.
    # We record the figure value and note the discrepancy in the report.
    "fig4a_peak_oos_r2": 0.24,
    # Fig. 4a / text: optimally chosen Pastor-Stambaugh level shrinkage
    # "achieves OOS R^2 lower than 5%". This is an upper bound.
    "fig4a_ps_level_shrinkage_max_oos_r2": 0.05,
    # Fig. 4b / text: a two-PC SDF captures "roughly two-thirds" of the
    # maximal OOS R^2; ten PCs achieve "nearly maximal" R^2.
    "fig4b_two_pc_share_of_max": 2 / 3,
}

# Order in which the dual-penalty method adds PCs as sparsity is relaxed
# (50 anomalies), stated in Section 4.2.1: "the first selected factor is
# PC1, followed by PC4, PC2, and PC9."
PC_SELECTION_ORDER_50_ANOMALIES = [1, 4, 2, 9]
