"""Tests for the portfolio-construction engine, using small hand-checkable cases."""

import numpy as np
import pandas as pd
import pytest

import build_portfolios as bp
from returns_table import parse_portfolio_name


def test_rank_transform_gives_tied_values_the_average_rank_and_divides_by_n_plus_1():
    # Paper footnote 14: tied lowest values both get rank 1.5; n counts non-missing values.
    out = bp.rank_transform([1.0, 1.0, 3.0, np.nan])
    np.testing.assert_allclose(out[:3], [1.5 / 4, 1.5 / 4, 3 / 4])
    assert np.isnan(out[3])


def test_normalize_is_zero_net_unit_gross_and_sets_missing_to_zero():
    z = bp.normalize_cross_section([0.1, 0.4, 0.2, np.nan, 0.9])
    assert z[3] == 0.0
    assert z.sum() == pytest.approx(0.0, abs=1e-12)
    assert np.abs(z).sum() == pytest.approx(1.0)
    assert z[z > 0].sum() == pytest.approx(0.5) and z[z < 0].sum() == pytest.approx(-0.5)


def test_normalize_constant_or_empty_cross_section_is_all_zero():
    assert not bp.normalize_cross_section([2.0, 2.0, 2.0]).any()
    assert not bp.normalize_cross_section([np.nan, np.nan]).any()


def test_gross_exposure_does_not_depend_on_the_number_of_stocks():
    rng = np.random.default_rng(0)
    for n in (10, 100, 1000):
        z = bp.normalize_cross_section(bp.rank_transform(rng.normal(size=n)))
        assert np.abs(z).sum() == pytest.approx(1.0)
        assert z.sum() == pytest.approx(0.0, abs=1e-12)


def test_size_filter_drops_stocks_below_a_hundredth_of_a_percent_of_aggregate():
    cap = pd.Series([1_000_000.0, 500.0, 90.0, np.nan], index=[10, 11, 12, 13])
    # threshold = 0.0001 * 1_000_590 = 100.059
    assert list(bp.size_filter_index(cap)) == [10, 11]


def test_characteristic_weights_rank_each_column_independently():
    chars = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [3.0, np.nan, 1.0]}, index=[1, 2, 3])
    w = bp.characteristic_weights(chars)
    assert w["a"].tolist() == pytest.approx([-0.5, 0.0, 0.5])
    assert w.loc[2, "b"] == 0.0 and w.loc[1, "b"] == pytest.approx(0.5)  # missing -> 0


def test_interactions_produce_1375_portfolios_for_50_anomalies_with_unit_gross():
    rng = np.random.default_rng(1)
    names = [f"a{i}" for i in range(50)]
    weights = pd.DataFrame(
        {n: bp.normalize_cross_section(rng.normal(size=200)) for n in names}
    )
    extra = bp.interaction_weights(weights)
    assert extra.shape[1] == 1275 + 50  # pairs incl. squares + cubes
    assert extra.shape[1] + 50 == 1375  # plus the 50 raw anomaly portfolios
    np.testing.assert_allclose(extra.sum(), 0.0, atol=1e-10)
    np.testing.assert_allclose(extra.abs().sum(), 1.0)
    kinds = {parse_portfolio_name(f"r_{c[2:]}" if c.startswith("r_") else c)[0] for c in extra.columns}
    assert kinds == {"square", "cube", "interaction"}


def test_interaction_is_the_renormalized_product_of_two_characteristics():
    weights = pd.DataFrame({"a": [0.5, -0.5, 0.0, 0.0], "b": [0.0, 0.5, -0.5, 0.0]})
    out = bp.interaction_weights(weights, include_cubes=False)
    product = weights["a"] * weights["b"]
    expected = bp.normalize_cross_section(product.to_numpy())
    np.testing.assert_allclose(out["r_a_x_b"], expected)


def test_buy_and_hold_weights_drift_within_the_month():
    weights = pd.DataFrame({"r_x": [0.5, -0.5]}, index=[1, 2])
    days = pd.bdate_range("2000-02-01", periods=2)
    daily = pd.DataFrame({1: [0.10, 0.02], 2: [-0.10, 0.04]}, index=days)
    out = bp.buy_and_hold_returns(weights, daily)
    day1 = 0.5 * 0.10 + (-0.5) * (-0.10)
    day2 = 0.5 * 1.10 * 0.02 + (-0.5) * 0.90 * 0.04  # weights drifted with day-1 returns
    np.testing.assert_allclose(out["r_x"], [day1, day2])


def test_missing_daily_returns_and_stocks_absent_from_the_data_count_as_zero():
    weights = pd.DataFrame({"r_x": [0.5, -0.25, -0.25]}, index=[1, 2, 3])
    days = pd.bdate_range("2000-02-01", periods=2)
    daily = pd.DataFrame({1: [0.10, np.nan], 2: [0.0, 0.0]}, index=days)  # stock 3 is absent
    out = bp.buy_and_hold_returns(weights, daily)
    np.testing.assert_allclose(out["r_x"], [0.05, 0.0])


def make_panel():
    rng = np.random.default_rng(2)
    permnos = list(range(1, 9))
    days = pd.bdate_range("2000-01-03", "2000-04-28")
    daily = pd.DataFrame(rng.normal(0, 0.01, (len(days), 8)), index=days, columns=permnos)
    dates = [pd.Timestamp("2000-01-31"), pd.Timestamp("2000-02-29"), pd.Timestamp("2000-03-31")]
    index = pd.MultiIndex.from_product([dates, permnos], names=["date", "permno"])
    chars = pd.DataFrame(
        {"a": rng.normal(size=len(index)), "b": rng.normal(size=len(index))}, index=index
    )
    cap = pd.Series(1_000.0, index=index)
    return chars, cap, daily


def test_end_to_end_matches_a_manual_computation_for_the_first_month():
    chars, cap, daily = make_panel()
    out = bp.build_portfolio_returns(chars, cap, daily)
    assert list(out.columns) == ["r_a", "r_b"]
    first = pd.Timestamp("2000-01-31")
    window = daily.loc[(daily.index > first) & (daily.index <= pd.Timestamp("2000-02-29"))]
    w = bp.characteristic_weights(chars.loc[first])
    manual = bp.buy_and_hold_returns(w.rename(columns=lambda c: f"r_{c}"), window)
    assert out.index.name == "date"  # the returns-table convention
    pd.testing.assert_frame_equal(
        out.loc[window.index].rename_axis("date"), manual.rename_axis("date")
    )
    assert out.index.min() == window.index.min()
    assert out.index.is_monotonic_increasing and not out.index.has_duplicates


def test_end_to_end_with_interactions_adds_all_pair_and_cube_columns():
    chars, cap, daily = make_panel()
    out = bp.build_portfolio_returns(chars, cap, daily, interactions=True)
    assert out.shape[1] == 2 + (2 * 3 // 2) + 2  # raw + pairs incl. squares + cubes
    assert {"r_a_sq", "r_b_cu", "r_a_x_b"} <= set(out.columns)


def test_size_filter_excludes_tiny_stocks_from_the_portfolios():
    chars, cap, daily = make_panel()
    tiny = chars.index.get_level_values("permno") == 8
    cap = cap.mask(tiny, 1e-3)  # stock 8 is far below 0.01% of the aggregate
    with_filter = bp.build_portfolio_returns(chars, cap, daily)
    only_seven = bp.build_portfolio_returns(
        chars[~tiny], cap[~tiny], daily.drop(columns=8)
    )
    pd.testing.assert_frame_equal(with_filter, only_seven)


def test_window_provider_gives_the_same_result_as_the_wide_frame():
    chars, cap, daily = make_panel()
    long = (
        daily.stack().rename("ret").rename_axis(["date", "permno"]).reset_index().sort_values("date")
    )
    window = bp.long_returns_window_provider(long)
    via_window = bp.build_portfolio_returns(chars, cap, window)
    via_frame = bp.build_portfolio_returns(chars, cap, daily)
    pd.testing.assert_frame_equal(via_window, via_frame, check_freq=False)


def test_window_provider_slices_start_exclusive_end_inclusive():
    days = pd.bdate_range("2000-01-03", periods=6)
    long = pd.DataFrame({"date": np.repeat(days, 2), "permno": [1, 2] * 6, "ret": 0.01})
    window = bp.long_returns_window_provider(long)
    out = window(days[1], days[3])
    assert list(out.index) == list(days[2:4])
