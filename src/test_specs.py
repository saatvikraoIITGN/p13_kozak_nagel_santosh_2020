"""Sanity tests for the pre-registered validation tolerances and extension spec.

These catch edits that would make the specs internally inconsistent (e.g. an
evaluation window that overlaps the baseline training sample, which would
introduce look-ahead).
"""

from extension_spec import EXTENSION
from settings import config
from validation_tolerances import VALIDATION


def test_validation_tolerances_are_sensible():
    assert 0 < VALIDATION.mkt_return_abs_monthly < 0.01
    assert 0.99 <= VALIDATION.mkt_return_corr_min <= 1.0
    assert VALIDATION.max_missing_trading_days >= 0
    assert VALIDATION.march_2020_min_trading_days == 22
    assert VALIDATION.net_weight_abs < 1e-6
    assert 0 < VALIDATION.filter_removed_share_max_jump < 1
    assert 0 < VALIDATION.posted_portfolio_corr_min <= 1
    assert (
        VALIDATION.posted_portfolio_corr_min
        <= VALIDATION.posted_portfolio_median_corr_min
        <= 1
    )
    assert VALIDATION.min_eligible_stocks > 0


def test_extension_has_no_lookahead():
    """Every evaluation window must start after the fixed kappa's training
    sample ends, so the fixed baseline is genuinely out of sample."""
    assert EXTENSION.covid_start > EXTENSION.baseline_train_end
    assert EXTENSION.covid_start < EXTENSION.covid_end
    for start, end in EXTENSION.comparison_windows.values():
        assert start > EXTENSION.baseline_train_end
        assert start < end


def test_comparison_windows_do_not_overlap_covid():
    for start, end in EXTENSION.comparison_windows.values():
        assert end < EXTENSION.covid_start or start > EXTENSION.covid_end


def test_extension_window_inside_data_range():
    assert EXTENSION.covid_end <= config("END_DATE")
    for _, end in EXTENSION.comparison_windows.values():
        assert end <= config("END_DATE")


def test_extension_window_type_is_consistent():
    assert EXTENSION.window_type in {"expanding", "rolling"}
    if EXTENSION.window_type == "rolling":
        assert EXTENSION.rolling_window_months > 0
    else:
        assert EXTENSION.rolling_window_months is None
    assert EXTENSION.reestimation_months > 0
    assert {EXTENSION.fixed_quantity, EXTENSION.robustness_fixed_quantity} == {
        "kappa",
        "gamma",
    }


def test_extension_uses_the_full_50_anomaly_set():
    """Decision of 2026-12-09 on issue #61: the full 50 own-built anomalies."""
    assert EXTENSION.n_portfolios == 50
