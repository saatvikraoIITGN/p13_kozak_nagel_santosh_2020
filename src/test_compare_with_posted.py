"""Tests for the comparison with the authors' posted portfolios."""

import numpy as np
import pandas as pd
import pytest

from compare_with_posted import annual_mean_percent, compare_portfolios, parquet_window_provider


def posted_table(n=300, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2000-01-03", periods=n, name="date")
    return pd.DataFrame({"rme": rng.normal(0, 0.01, n), "r_a": rng.normal(0, 0.01, n),
                         "r_b": rng.normal(0, 0.01, n)}, index=idx)


def test_identical_series_have_unit_correlation_and_means_after_rescaling():
    posted = posted_table()
    ours = posted[["r_a", "r_b"]] * 3.0  # different leverage, same signal
    out = compare_portfolios(ours, posted)
    assert out["correlation"].tolist() == pytest.approx([1.0, 1.0])
    scaled = posted["r_a"] / posted["r_a"].std() * posted["rme"].std()
    assert out.loc["a", "mean_ours_pct"] == pytest.approx(annual_mean_percent(scaled))


def test_a_sign_error_shows_up_as_negative_correlation():
    posted = posted_table()
    out = compare_portfolios(-posted[["r_a"]], posted)
    assert out.loc["a", "correlation"] == pytest.approx(-1.0)


def test_only_common_dates_and_common_columns_are_compared():
    posted = posted_table()
    ours = posted[["r_a"]].iloc[100:200].assign(r_extra=0.0)
    out = compare_portfolios(ours, posted)
    assert list(out.index) == ["a"] and out["days"].iloc[0] == 100


def test_parquet_window_provider_reads_only_the_requested_days():
    days = pd.bdate_range("2000-12-20", "2001-01-12")
    frames = {}
    for year in (2000, 2001):
        d = days[days.year == year]
        frames[year] = pd.DataFrame({"permno": np.repeat([1, 2], len(d)), "date": np.tile(d, 2), "ret": 0.01})
    window = parquet_window_provider({2000, 2001}, lambda year, cols: frames[year][cols])
    out = window(pd.Timestamp("2000-12-28"), pd.Timestamp("2001-01-03"))
    assert out.index.min() > pd.Timestamp("2000-12-28") and out.index.max() == pd.Timestamp("2001-01-03")
    assert set(out.columns) == {1, 2}
