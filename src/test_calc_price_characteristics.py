"""Tests for the CRSP-only characteristics, using hand-checkable monthly panels."""

import numpy as np
import pandas as pd
import pytest

import calc_price_characteristics as pc


def monthly_returns(values_by_permno, start="2000-01-31"):
    months = pd.date_range(start, periods=len(next(iter(values_by_permno.values()))), freq="ME")
    return pd.DataFrame(values_by_permno, index=months)


def numbered(n=70, permno=1):
    """Returns r_k = 0.001 * k for month k=1..n, so every lag has a unique value."""
    return monthly_returns({permno: [0.001 * k for k in range(1, n + 1)]})


def test_strev_is_the_return_of_the_month_that_just_ended():
    ret = numbered()
    assert pc.strev(ret).iloc[10, 0] == pytest.approx(0.011)  # month index 10 -> k=11


def test_mom_skips_the_latest_month_and_compounds_six_months():
    ret = numbered()
    m = 20  # formation month index; return of month m is r_{t-1}
    expected = np.prod([1 + ret.iloc[m - k, 0] for k in range(1, 7)]) - 1  # months m-1..m-6
    assert pc.mom(ret).iloc[m, 0] == pytest.approx(expected)
    assert np.isnan(pc.mom(ret).iloc[5, 0])  # not enough history


def test_mom12_uses_eleven_months_skipping_the_latest():
    ret = numbered()
    m = 30
    expected = np.prod([1 + ret.iloc[m - k, 0] for k in range(1, 12)]) - 1  # months m-1..m-11
    assert pc.mom12(ret).iloc[m, 0] == pytest.approx(expected)


def test_momrev_is_months_m_minus_13_to_m_minus_18():
    ret = numbered()
    m = 40
    expected = np.prod([1 + ret.iloc[m - k, 0] for k in range(13, 19)]) - 1
    assert pc.momrev(ret).iloc[m, 0] == pytest.approx(expected)


def test_lrrev_covers_months_m_minus_12_to_m_minus_59_and_needs_all_of_them():
    ret = numbered(n=80)
    m = 65
    expected = np.prod([1 + ret.iloc[m - k, 0] for k in range(12, 60)]) - 1
    assert pc.lrrev(ret).iloc[m, 0] == pytest.approx(expected)
    assert np.isnan(pc.lrrev(ret).iloc[50, 0])  # fewer than 48 prior months
    broken = ret.copy()
    broken.iloc[m - 30, 0] = np.nan  # one missing month inside the window
    assert np.isnan(pc.lrrev(broken).iloc[m, 0])


def test_season_averages_same_calendar_month_in_prior_years():
    ret = numbered()
    m = 66  # predicting month m+1; same calendar month was m-11, m-23, m-35, m-47, m-59
    expected = np.mean([ret.iloc[m - j, 0] for j in (11, 23, 35, 47, 59)])
    assert pc.season(ret).iloc[m, 0] == pytest.approx(expected)
    # With only one prior year available the average is still defined
    assert pc.season(ret).iloc[12, 0] == pytest.approx(ret.iloc[1, 0])


def test_size_holds_the_june_market_equity_until_the_next_june():
    months = pd.date_range("2000-01-31", periods=30, freq="ME")
    me = pd.DataFrame({1: np.arange(100.0, 130.0)}, index=months)
    out = pc.size(me)
    june_2000, june_2001 = me.loc["2000-06-30", 1], me.loc["2001-06-30", 1]
    assert out.loc["2000-06-30", 1] == june_2000  # formed at end of June, used for July
    assert out.loc["2001-05-31", 1] == june_2000
    assert out.loc["2001-06-30", 1] == june_2001
    assert np.isnan(out.loc["2000-03-31", 1])  # no earlier June in the data


def test_price_is_log_of_a_positive_price():
    prc = pd.DataFrame({1: [10.0, np.nan, -3.0]})
    out = pc.price(prc)
    assert out.iloc[0, 0] == pytest.approx(np.log(10.0))
    assert np.isnan(out.iloc[1, 0]) and np.isnan(out.iloc[2, 0])


def test_ciss_is_equity_growth_not_explained_by_returns():
    n = 80
    ret = monthly_returns({1: [0.01] * n})
    # market equity doubles between month m-59 and m-12 with a flat 1% monthly return
    me = pd.DataFrame({1: np.r_[np.full(30, 100.0), np.full(n - 30, 200.0)]}, index=ret.index)
    m = 70
    expected = np.log(me.iloc[m - 12, 0] / me.iloc[m - 59, 0]) - 48 * np.log(1.01)
    assert pc.ciss(ret, me).iloc[m, 0] == pytest.approx(expected)


def test_shvol_averages_three_months_of_volume_over_shares():
    vol = pd.DataFrame({1: [100.0, 200.0, 300.0, 400.0]})
    shrout = pd.DataFrame({1: [1000.0] * 4})
    out = pc.shvol(vol, shrout)
    assert np.isnan(out.iloc[1, 0])  # fewer than three months
    assert out.iloc[3, 0] == pytest.approx((200 + 300 + 400) / 3 / 1000)


def make_panel(n_months=72, n_stocks=5, seed=0):
    rng = np.random.default_rng(seed)
    months = pd.date_range("2000-01-31", periods=n_months, freq="ME")
    rows = []
    for permno in range(1, n_stocks + 1):
        price = 20.0
        for m in months:
            r = rng.normal(0.01, 0.08)
            price *= 1 + r
            rows.append(dict(month=m, permno=permno, ret=r, me=price * 1e6, prc=price,
                             shrout=1e6, vol=1e6 * rng.uniform(0.5, 1.5)))
    return pd.DataFrame(rows)


def test_price_characteristics_returns_aligned_frames_with_all_implemented_columns():
    chars, cap = pc.price_characteristics(make_panel())
    assert list(chars.columns) == pc.IMPLEMENTED
    assert chars.index.equals(cap.index) and chars.index.names == ["date", "permno"]
    assert cap.notna().all() and (cap > 0).all()
    last = chars.loc[chars.index.get_level_values("date").max()]
    assert last[["strev", "mom", "mom12", "momrev", "lrrev", "price", "ciss", "shvol"]].notna().all().all()


def test_a_missing_calendar_month_is_a_gap_not_a_shift():
    panel = make_panel(n_months=30)
    dropped = panel[~((panel["permno"] == 1) & (panel["month"] == pd.Timestamp("2001-03-31")))]
    chars, _ = pc.price_characteristics(dropped)
    row = chars.xs(1, level="permno").loc["2001-06-30"]
    assert np.isnan(row["mom12"])
