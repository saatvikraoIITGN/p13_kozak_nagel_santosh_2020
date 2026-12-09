"""Tolerances for data validation checks, fixed BEFORE any results exist.

Data validation checks the data itself against independent sources or known
identities (unit tests check code against inputs we built). Each tolerance
below is committed before the checks are run. If a check fails, record the
failure in the report as a known gap instead of widening the tolerance; a
change after results exist needs a PR explaining why it is not motivated by a
failing check.

Checks (agreed with the instructor, see README "Data validation"):
1. Market return built from CRSP stock data vs the published CRSP
   value-weighted market return.
2. No missing trading days, especially in March 2020.
3. Long-short anomaly portfolio weights net to zero.
4. The paper's market-cap filter removes a stable share of stocks each month.
5. Our portfolio returns vs the authors' posted portfolios (SCS repo) over
   their common sample.

Changes made after seeing preliminary results (documented for transparency)
---------------------------------------------------------------------------
After a first partial run (1970-1973 data) the market-return and size-filter
checks were scoped to start at the paper's sample (November 1973,
``PAPER_ANOMALY_START``) instead of the start of the pulled data. Reason: NASDAQ
stocks enter CRSP in December 1972, which roughly doubles the stock count and
moves the share removed by the size filter by 10.8 points in one month, a known
coverage break outside the sample the portfolios use. NO THRESHOLD in this file
was changed. The full-sample worst-month market-return gap is still reported
(``max_abs_diff_all``). Later review (PR #40) also made the checks use the
intended sample from ``settings.py`` rather than the data's own first and last
dates, and added an independent NYSE-calendar check for the days after the
CRSP index ends (``crsp.dsi`` stops in 2024).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationTolerances:
    """Pass/fail thresholds for the data validation checks.

    Attributes
    ----------
    mkt_return_abs_monthly
        Max |our VW monthly return - CRSP vwretd| in return units. The two
        series use the same stocks and weights up to universe filters and
        rounding, so they should agree within a few basis points.
    mkt_return_corr_min
        Min correlation between our market return and CRSP vwretd.
    max_missing_trading_days
        Max trading days (NYSE calendar) absent from the daily data over the
        sample. Zero: a gap would silently drop volatile days.
    march_2020_min_trading_days
        Trading days required in March 2020 (the month had 22).
    net_weight_abs
        Max |sum of long-short portfolio weights| in any formation month.
    filter_removed_share_max_jump
        Max month-over-month change in the share of stocks removed by the
        market-cap filter. Larger jumps flag a data break, not economics.
    posted_portfolio_corr_min
        Min per-portfolio correlation between our anomaly portfolio returns
        and the authors' posted return for the same anomaly.
    posted_portfolio_median_corr_min
        Min median of those correlations across the 50 anomalies.
    min_eligible_stocks
        Min number of eligible stocks in any month of the paper's samples.
    """

    mkt_return_abs_monthly: float
    mkt_return_corr_min: float
    max_missing_trading_days: int
    march_2020_min_trading_days: int
    net_weight_abs: float
    filter_removed_share_max_jump: float
    posted_portfolio_corr_min: float
    posted_portfolio_median_corr_min: float
    min_eligible_stocks: int


VALIDATION = ValidationTolerances(
    # 10 bp: universe and delisting treatment can differ slightly from the
    # CRSP index construction, but not by more than a tenth of a percent.
    mkt_return_abs_monthly=0.0010,
    # Same stocks, same weights: correlation should be essentially one.
    mkt_return_corr_min=0.999,
    max_missing_trading_days=0,
    # NYSE traded on 22 days in March 2020.
    march_2020_min_trading_days=22,
    # Weights are normalized; only floating-point error is allowed.
    net_weight_abs=1e-8,
    # A 5 percentage point jump in the removed share in one month is far
    # larger than ordinary variation in the cross-section of market caps.
    filter_removed_share_max_jump=0.05,
    # Appendix D leaves room for interpretation and data vintages differ, so
    # an individual anomaly must still be clearly the same signal (0.80) and
    # the typical anomaly nearly identical (0.95).
    posted_portfolio_corr_min=0.80,
    posted_portfolio_median_corr_min=0.95,
    # Enough stocks that each of 50 anomaly sorts has non-trivial bins.
    min_eligible_stocks=500,
)
