"""Tests for assembling the own-build returns table."""

import numpy as np
import pandas as pd
import pytest

from assemble_own_returns_table import assemble_returns_table, scale_factors
from returns_table import validate_returns_table


def world(n=600, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2000-01-03", periods=n, name="date")
    ff = pd.DataFrame({"mktrf": rng.normal(0.0003, 0.01, n), "rf": 0.0001}, index=dates)
    portfolios = pd.DataFrame(
        {"r_a": rng.normal(0, 0.002, n), "r_b": rng.normal(0, 0.05, n)}, index=dates
    )  # very different raw volatilities
    return portfolios, ff


def test_every_portfolio_gets_the_markets_volatility_in_the_scaling_window():
    portfolios, ff = world()
    window = ("2000-01-03", "2001-12-31")
    table = assemble_returns_table(portfolios, ff, window)
    inside = table.loc[window[0]:window[1]]
    for column in ["r_a", "r_b"]:
        assert inside[column].std() == pytest.approx(inside["rme"].std(), rel=1e-10)


def test_scale_factors_use_only_the_window_so_later_data_cannot_leak_in():
    portfolios, ff = world()
    window = ("2000-01-03", "2001-12-31")
    factors = scale_factors(portfolios, ff["mktrf"], window)
    altered = portfolios.copy()
    altered.loc["2002-01-01":] *= 100.0  # the future changes completely (e.g. a crisis)
    pd.testing.assert_series_equal(factors, scale_factors(altered, ff["mktrf"], window))


def test_table_follows_the_returns_table_schema_and_the_identity_rme_equals_mkt_minus_rf():
    portfolios, ff = world()
    table = assemble_returns_table(portfolios, ff, ("2000-01-03", "2001-12-31"))
    validate_returns_table(table)  # does not raise
    assert list(table.columns[:3]) == ["rme", "rf", "mkt"]
    np.testing.assert_allclose(table["rme"], table["mkt"] - table["rf"])
    assert table.index.name == "date" and table.index.is_monotonic_increasing


def test_only_dates_present_in_both_inputs_are_kept():
    portfolios, ff = world()
    table = assemble_returns_table(portfolios.iloc[:500], ff.iloc[50:], ("2000-03-01", "2001-12-31"))
    assert table.index.min() == ff.index[50] and table.index.max() == portfolios.index[499]


def test_a_portfolio_with_no_variation_in_the_window_is_rejected():
    portfolios, ff = world()
    portfolios["r_flat"] = 0.0
    with pytest.raises(ValueError, match="no variation"):
        assemble_returns_table(portfolios, ff, ("2000-01-03", "2001-12-31"))


def test_drop_constant_removes_flat_portfolios_with_a_loud_warning():
    portfolios, ff = world()
    portfolios["r_flat"] = 0.0
    with pytest.warns(UserWarning, match="r_flat"):
        table = assemble_returns_table(portfolios, ff, ("2000-01-03", "2001-12-31"), drop_constant=True)
    assert "r_flat" not in table.columns and {"r_a", "r_b"} <= set(table.columns)
