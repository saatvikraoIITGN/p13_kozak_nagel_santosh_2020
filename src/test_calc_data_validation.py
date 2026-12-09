"""Tests for the data validation functions, using small synthetic data."""

import numpy as np
import pandas as pd
import pytest

from calc_data_validation import (
    add_lagged_market_cap,
    apply_size_filter,
    calc_sample_attrition,
    calc_value_weighted_daily,
    check_market_return,
    check_sample_coverage,
    nyse_trading_days,
    summarize_year,
    monthly_market_return_comparison,
    check_net_zero_weights,
    check_posted_portfolio_correlation,
    check_size_filter,
    check_trading_days,
    compound_to_monthly,
    attrition_table_tex,
    figure_caption_tex,
    results_table_tex,
)


def frame(rows):
    return pd.DataFrame(rows, columns=["permno", "date", "ret", "market_cap"]).assign(
        date=lambda d: pd.to_datetime(d["date"])
    )


def test_lag_is_per_stock_and_crosses_chunk_boundary():
    carry = frame([(1, "2019-12-31", 0.0, 100.0), (2, "2019-12-31", 0.0, 50.0)])
    df = frame([(1, "2020-01-02", 0.01, 110.0), (2, "2020-01-02", 0.02, 60.0)])
    out = add_lagged_market_cap(df, carry).set_index("permno")
    assert out.loc[1, "lag_cap"] == 100.0 and out.loc[2, "lag_cap"] == 50.0
    # without a carry the first day has no lag
    assert add_lagged_market_cap(df)["lag_cap"].isna().all()


def test_value_weighted_return_uses_previous_day_cap():
    df = frame(
        [
            (1, "2020-01-02", 0.10, 100.0),
            (2, "2020-01-02", 0.00, 300.0),
            (1, "2020-01-03", 0.10, 110.0),
            (2, "2020-01-03", 0.00, 300.0),
        ]
    )
    daily = calc_value_weighted_daily(add_lagged_market_cap(df))
    # Only 2020-01-03 has lagged caps: weights 100/(100+300) and 300/400
    assert daily.index.tolist() == [pd.Timestamp("2020-01-03")]
    assert daily["vw_ret"].iloc[0] == pytest.approx(0.10 * 100 / 400)
    assert daily["n_stocks"].iloc[0] == 2


def test_compound_to_monthly():
    daily = pd.Series(
        [0.1, 0.1, 0.2], index=pd.to_datetime(["2020-01-02", "2020-01-03", "2020-02-03"])
    )
    monthly = compound_to_monthly(daily)
    assert monthly.iloc[0] == pytest.approx(1.1 * 1.1 - 1)
    assert monthly.iloc[1] == pytest.approx(0.2)


def test_size_filter_drops_tiny_stocks():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2020-01-02"] * 3),
            "permno": [1, 2, 3],
            "lag_cap": [1_000_000.0, 500.0, 9.0],
        }
    )
    out = apply_size_filter(df, share=0.0001)  # threshold = 0.0001 * 1_000_509 = 100.05
    assert out["eligible"].tolist() == [True, True, False]


def _index(values):
    dates = pd.bdate_range("2020-01-01", periods=len(values))
    return dates, pd.Series(values, index=dates)


def test_market_return_check_passes_when_series_agree_and_fails_when_not():
    dates = pd.bdate_range("2020-01-01", "2020-06-30")
    rng = np.random.default_rng(0)
    base = pd.Series(rng.normal(0, 0.01, len(dates)), index=dates)
    index = pd.DataFrame({"date": dates, "vwretd": base.to_numpy()})
    good = pd.DataFrame({"vw_ret": base + 1e-6})
    assert check_market_return(good, index)["passed"]
    bad = pd.DataFrame({"vw_ret": base + 0.01})
    result = check_market_return(bad, index)
    assert not result["passed"] and result["max_abs_diff"] > 0.001


def test_trading_day_check_flags_a_missing_day():
    index_days = pd.bdate_range("2020-03-02", "2020-03-31")
    assert check_trading_days(index_days, index_days)["march_2020_days"] == 22
    assert check_trading_days(index_days, index_days)["passed"]
    result = check_trading_days(index_days.delete(5), index_days)
    assert result["missing_days"] == 1 and not result["passed"]


def test_size_filter_check_flags_a_jump_in_removed_share():
    idx = pd.to_datetime(["2020-01-15", "2020-02-15", "2020-03-16"])
    stable = pd.DataFrame(
        {
            "stocks_raw": [1000] * 3,
            "stocks_with_return": [1000] * 3,
            "stocks_with_lag_cap": [1000] * 3,
            "eligible": [800, 805, 800],
        },
        index=idx,
    )
    assert check_size_filter(stable)["passed"]
    broken = stable.assign(eligible=[800, 800, 400])
    assert not check_size_filter(broken)["passed"]


def test_attrition_is_cumulative_and_starts_at_paper_sample():
    idx = pd.to_datetime(["1970-01-02", "1973-11-01", "1973-11-02"])
    counts = pd.DataFrame(
        {
            "stocks_raw": [100, 10, 10],
            "stocks_with_return": [90, 9, 9],
            "stocks_with_lag_cap": [80, 8, 8],
            "eligible": [70, 7, 7],
        },
        index=idx,
    )
    table = calc_sample_attrition(counts)
    assert table["Stock-days"].tolist() == [20, 18, 16, 14]
    assert table["Share of raw"].iloc[-1] == pytest.approx(0.7)


def test_net_zero_weights():
    w = pd.DataFrame({"a": [0.5, 0.2], "b": [-0.5, -0.2]})
    assert check_net_zero_weights(w)["passed"]
    assert not check_net_zero_weights(w.assign(b=[-0.4, -0.2]))["passed"]


def test_posted_portfolio_correlation_tolerances():
    idx = pd.date_range("2000-01-03", periods=200, freq="B")
    rng = np.random.default_rng(1)
    theirs = pd.DataFrame(rng.normal(size=(200, 3)), index=idx, columns=list("abc"))
    near = theirs + rng.normal(scale=0.01, size=theirs.shape)
    assert check_posted_portfolio_correlation(near, theirs)["passed"]
    noisy = near.assign(a=rng.normal(size=200))
    assert not check_posted_portfolio_correlation(noisy, theirs)["passed"]


def test_results_table_reports_pass_and_fail_counts():
    results = pd.DataFrame(
        {
            "check": ["Market return vs CRSP vwretd (monthly)", "Size filter_x"],
            "tolerance": ["max diff <= 0.001", "jump <= 0.05"],
            "passed": [True, False],
        }
    )
    tex = results_table_tex(results)
    assert "1 of 2 checks passed" in tex
    assert "Pass" in tex and "Fail" in tex
    assert "filter\\_x" in tex  # underscores are escaped


def test_figure_caption_states_minimum_and_covid_average():
    idx = pd.period_range("2019-12", "2020-03", freq="M")
    monthly = pd.DataFrame({"eligible": [900.0, 800.0, 700.0, 600.0]}, index=idx)
    caption = figure_caption_tex(monthly)
    assert "600" in caption and "never falls below" in caption
    low = pd.DataFrame({"eligible": [900.0, 100.0, 700.0, 600.0]}, index=idx)
    assert "falls below" in figure_caption_tex(low)


def test_attrition_table_escapes_percent_signs():
    table = pd.DataFrame(
        {"Stage": ["Raw", "Filtered"], "Stock-days": [100, 60], "Share of raw": [1.0, 0.6]}
    )
    tex = attrition_table_tex(table)
    assert "60.0\\%" in tex
    assert "60.0% " not in tex.replace("60.0\\%", "")


def test_size_filter_check_ignores_the_known_pre_sample_coverage_break():
    idx = pd.to_datetime(["1972-11-15", "1972-12-15", "1974-01-15", "1974-02-15"])
    counts = pd.DataFrame(
        {
            "stocks_raw": [2000, 4000, 4000, 4000],
            "stocks_with_return": [2000, 4000, 4000, 4000],
            "stocks_with_lag_cap": [2000, 4000, 4000, 4000],
            "eligible": [1000, 1200, 1300, 1310],  # share removed jumps in Dec 1972
        },
        index=idx,
    )
    assert check_size_filter(counts, start=pd.Timestamp("1973-11-01"))["passed"]
    assert not check_size_filter(counts, start=pd.Timestamp("1972-01-01"))["passed"]


def test_market_return_check_reports_full_sample_worst_month_separately():
    dates = pd.bdate_range("1973-01-01", "1974-06-28")
    base = pd.Series(0.001, index=dates)
    index = pd.DataFrame({"date": dates, "vwretd": base.to_numpy()})
    ours = base.copy()
    ours[(ours.index >= "1973-02-01") & (ours.index < "1973-03-01")] += 0.01  # early break
    result = check_market_return(pd.DataFrame({"vw_ret": ours}), index)
    assert result["max_abs_diff_all"] > 0.05 and result["passed"]


def test_monthly_comparison_reports_ours_crsp_and_the_signed_difference():
    dates = pd.bdate_range("2000-01-03", "2000-03-31")
    index = pd.DataFrame({"date": dates, "vwretd": 0.001})
    ours = pd.DataFrame({"vw_ret": pd.Series(0.001, index=dates) + 0.0001})
    out = monthly_market_return_comparison(ours, index)
    assert list(out.columns) == ["ours", "crsp", "diff"]
    assert (out["diff"] > 0).all() and len(out) == 3


# ---- review of PR #40: sample boundaries, post-index calendar, cumulative counts --------
def test_sample_coverage_detects_a_missing_year_at_either_end_or_in_the_middle():
    start, end = pd.Timestamp("2000-01-01"), pd.Timestamp("2004-12-31")
    assert check_sample_coverage([2000, 2001, 2002, 2003, 2004], start, end)["passed"]
    for years, missing in [([2001, 2002, 2003, 2004], "2000"), ([2000, 2001, 2002, 2003], "2004"),
                           ([2000, 2001, 2003, 2004], "2002")]:
        result = check_sample_coverage(years, start, end)
        assert not result["passed"] and result["missing_years"] == missing
    # years beyond the intended sample are not an error
    assert check_sample_coverage([1999, 2000, 2001, 2002, 2003, 2004, 2005], start, end)["passed"]


def test_trading_days_after_the_index_ends_are_checked_against_the_extra_calendar():
    index_days = pd.bdate_range("2024-12-02", "2024-12-31")
    extra = pd.bdate_range("2025-01-02", "2025-01-10")  # an exchange calendar after the index ends
    stock = index_days.union(extra)
    assert check_trading_days(stock, index_days, extra_dates=extra)["passed"]
    broken = check_trading_days(stock.delete(len(stock) - 3), index_days, extra_dates=extra)
    assert not broken["passed"] and broken["missing_days"] == 1
    assert broken["last_expected_day"] == "2025-01-10"
    # without the extra calendar the same gap would have gone unnoticed
    assert check_trading_days(stock.delete(len(stock) - 3), index_days)["passed"]


def test_nyse_calendar_knows_2025_holidays_and_has_250_trading_days():
    days = nyse_trading_days("2025-01-01", "2025-12-31")
    assert len(days) == 250
    assert pd.Timestamp("2025-07-03") in days and pd.Timestamp("2025-07-04") not in days  # holiday
    assert days.tz is None


def test_filter_stage_counts_are_cumulative_subsets_of_one_another():
    dates = pd.to_datetime(["2001-02-01", "2001-02-02"])
    rows = []
    for permno, ret, cap in [(1, 0.01, 1_000_000.0), (2, np.nan, 1_000_000.0), (3, 0.02, 1.0), (4, 0.00, 500_000.0)]:
        for d in dates:
            rows.append(dict(permno=permno, date=d, ret=ret, market_cap=cap))
    daily, counts, _ = summarize_year(pd.DataFrame(rows))
    day2 = counts.loc[pd.Timestamp("2001-02-02")]
    # stock 2 has no return, stock 3 is far below 0.01% of aggregate cap
    assert day2["stocks_raw"] == 4 and day2["stocks_with_return"] == 3
    assert day2["stocks_with_lag_cap"] == 3  # not 4: the stock without a return is excluded
    assert day2["eligible"] == 2
    assert (counts["stocks_raw"] >= counts["stocks_with_return"]).all()
    assert (counts["stocks_with_return"] >= counts["stocks_with_lag_cap"]).all()
    assert (counts["stocks_with_lag_cap"] >= counts["eligible"]).all()


def test_sample_attrition_defaults_to_the_papers_sample_start_not_a_hardcoded_date():
    import inspect

    from calc_data_validation import PAPER_SAMPLE_START, calc_sample_attrition

    assert inspect.signature(calc_sample_attrition).parameters["start"].default == PAPER_SAMPLE_START
