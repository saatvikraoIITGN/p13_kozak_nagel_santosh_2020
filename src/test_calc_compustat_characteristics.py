"""Tests for the Compustat-annual characteristics, with hand-computed values."""

import numpy as np
import pandas as pd
import pytest

import calc_compustat_characteristics as cc


def firm(**overrides):
    """One firm-year with current and prior-year items and simple round numbers."""
    base = dict(
        at=200.0, at_l1=160.0, at_l2=120.0, act=80.0, act_l1=60.0, che=20.0, che_l1=10.0,
        lct=50.0, lct_l1=40.0, dlc=10.0, dlc_l1=5.0, dltt=30.0, dltt_l1=30.0, txp=4.0, txp_l1=2.0,
        dp=10.0, dp_l1=8.0, mib=0.0, pstk=0.0, ceq=90.0, be=90.0, ppegt=150.0, ppegt_l1=130.0,
        ppent=100.0, ppent_l1=90.0, invt=30.0, invt_l1=20.0, capx=25.0, capx_l1=20.0,
        sale=300.0, sale_l1=200.0, cogs=180.0, cogs_l1=160.0, revt=300.0, revt_l1=200.0, gp=120.0,
        rect=40.0, rect_l1=30.0, aco=5.0, aco_l1=4.0, intan=10.0, intan_l1=8.0, ao=6.0, ao_l1=5.0,
        ap=25.0, ap_l1=20.0, lco=15.0, lco_l1=12.0, lo=8.0, lo_l1=7.0, ib=30.0, ib_l1=20.0,
        oancf=45.0, dltis=12.0, prstkc=3.0, sstk=1.0, dvt=6.0, me_dec=600.0,
    )
    base.update(overrides)
    return pd.DataFrame(
        [base], index=pd.MultiIndex.from_tuples([(pd.Timestamp("2001-06-30"), 1)], names=["date", "permno"])
    )


def one(fn, **overrides):
    return float(fn(firm(**overrides)).iloc[0])


def test_simple_ratios():
    assert one(cc.value) == pytest.approx(90 / 600)
    assert one(cc.prof) == pytest.approx(120 / 200)
    assert one(cc.gmargins) == pytest.approx(120 / 300)
    assert one(cc.aturnover) == pytest.approx(300 / 200)
    assert one(cc.growth) == pytest.approx(200 / 160)
    assert one(cc.sgrowth) == pytest.approx(300 / 200)
    assert one(cc.igrowth) == pytest.approx(25 / 20)
    assert one(cc.invcap) == pytest.approx(25 / 100)
    assert one(cc.lev) == pytest.approx(200 / 600)
    assert one(cc.roaa) == pytest.approx(30 / 200)
    assert one(cc.roea) == pytest.approx(30 / 90)
    assert one(cc.sp) == pytest.approx(300 / 600)
    assert one(cc.divp) == pytest.approx(6 / 600)
    assert one(cc.ep) == pytest.approx(30 / 600)
    assert one(cc.cfp) == pytest.approx((30 + 10) / 600)


def test_a_non_positive_denominator_gives_missing_not_infinity():
    assert np.isnan(one(cc.value, me_dec=0.0))
    assert np.isnan(one(cc.growth, at_l1=-5.0))
    assert np.isnan(one(cc.roea, be=np.nan))


def test_noa_and_investment_follow_the_documented_formulas():
    operating = 200 - 20
    financing = 200 - 10 - 30 - 0 - 0 - 90
    assert one(cc.noa) == pytest.approx((operating - financing) / 160)
    assert one(cc.inv) == pytest.approx(((150 - 130) + (30 - 20)) / 160)


def test_accruals_uses_changes_over_average_assets():
    change = (80 - 60) - (20 - 10) - (50 - 40) + (10 - 5) + (4 - 2) - (10 - 8)
    assert one(cc.accruals) == pytest.approx(change / ((200 + 160) / 2))


def test_gltnoa_is_noa_growth_minus_accruals():
    noa_now = (40 + 30 + 5 + 100 + 10 + 6 - 25 - 15 - 8) / 200
    noa_prev = (30 + 20 + 4 + 90 + 8 + 5 - 20 - 12 - 7) / 160
    acc = ((40 - 30) + (30 - 20) + (5 - 4) - (25 - 20) - (15 - 12) - 10) / ((200 + 160) / 2)
    assert one(cc.gltnoa) == pytest.approx((noa_now - noa_prev) - acc)


def test_indicators_treat_a_missing_input_as_no():
    # debtiss is 1[DLTISS <= 0]: 1 when no debt was issued, and a missing item counts as no issuance
    assert one(cc.debtiss) == 0.0 and one(cc.debtiss, dltis=0.0) == 1.0
    assert one(cc.debtiss, dltis=np.nan) == 1.0
    assert one(cc.repurch) == 1.0 and one(cc.repurch, prstkc=0.0) == 0.0
    assert one(cc.repurch, prstkc=np.nan) == 0.0  # missing is not a repurchase, and not dropped


def test_fscore_counts_the_signals_that_hold_and_a_missing_input_scores_zero():
    # all nine signals hold for the default firm
    assert one(cc.fscore) == 9.0
    # a loss with negative cash flow fails four signals: ib > 0, rising ROA, cfo > 0, cfo > ib
    assert one(cc.fscore, ib=-5.0, oancf=-10.0) == 5.0
    # no cash-flow data (before 1988): the two cash-flow signals score 0, so the score is out of seven
    assert one(cc.fscore, oancf=np.nan) == 7.0
    # the score is missing only when the firm has no total assets
    assert np.isnan(one(cc.fscore, **{"at": np.nan}))


def test_rank_sums_need_every_component():
    idx = pd.MultiIndex.from_product([[pd.Timestamp("2001-06-30")], [1, 2, 3]], names=["date", "permno"])
    chars = pd.DataFrame({"value": [0.1, 0.2, 0.3], "prof": [0.3, 0.2, np.nan]}, index=idx)
    mom = pd.Series([0.5, 0.1, 0.2], index=idx)
    out = cc.rank_sums(chars, mom)
    assert out.loc[(pd.Timestamp("2001-06-30"), 1), "valprof"] == pytest.approx(1 / 4 + 2 / 3)  # value rank 1/(3+1); prof rank 2/(2+1)
    assert np.isnan(out.loc[(pd.Timestamp("2001-06-30"), 3), "valprof"])
    assert np.isnan(out.loc[(pd.Timestamp("2001-06-30"), 3), "valmomprof"])
    assert out.loc[(pd.Timestamp("2001-06-30"), 2), "valmom"] == pytest.approx(2 / 4 + 1 / 4)


def test_annual_characteristics_returns_every_implemented_column():
    x = pd.concat([firm(), firm(me_dec=900.0).rename(index={1: 2}, level="permno")])
    mom = pd.Series([0.1, 0.2], index=x.index)
    out = cc.annual_characteristics(x, mom)
    assert list(out.columns) == cc.IMPLEMENTED
    assert cc.annual_characteristics(x).columns.tolist() == cc.ANNUAL + ["valprof"]
