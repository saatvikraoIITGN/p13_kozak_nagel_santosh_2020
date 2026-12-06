"""Tests for the daily-to-monthly cleaning step."""

import numpy as np
import pandas as pd
import pytest

from calc_monthly_panel import monthly_panel_from_daily


def daily_frame():
    days = pd.to_datetime(["2000-01-03", "2000-01-04", "2000-01-31", "2000-02-01", "2000-02-02"])
    rows = []
    for permno, rets in [(1, [0.10, -0.05, 0.02, 0.01, np.nan]), (2, [np.nan] * 5)]:
        for i, (d, r) in enumerate(zip(days, rets)):
            rows.append(
                dict(permno=permno, date=d, ret=r, prc=-(10.0 + i), vol=100.0, market_cap=1e6 * (1 + i),
                     shrout=5e4, primaryexch="N", siccd=1234)
            )
    return pd.DataFrame(rows)


def test_monthly_return_compounds_daily_returns_and_months_do_not_mix():
    panel = monthly_panel_from_daily(daily_frame()).set_index(["permno", "month"])
    jan = panel.loc[(1, pd.Timestamp("2000-01-31"))]
    assert jan["ret"] == pytest.approx(1.10 * 0.95 * 1.02 - 1)
    feb = panel.loc[(1, pd.Timestamp("2000-02-29"))]
    assert feb["ret"] == pytest.approx(0.01)  # the NaN day is skipped, not zeroed into a loss
    assert jan["n_days"] == 3 and feb["n_days"] == 2


def test_month_end_values_volume_and_absolute_price():
    panel = monthly_panel_from_daily(daily_frame()).set_index(["permno", "month"])
    jan = panel.loc[(1, pd.Timestamp("2000-01-31"))]
    assert jan["me"] == 3e6 and jan["prc"] == 12.0 and jan["vol"] == 300.0  # last obs; |prc|; summed
    assert jan["shrout"] == 5e4 and jan["exch"] == "N" and jan["siccd"] == 1234


def test_a_month_with_no_returns_is_nan_not_zero():
    panel = monthly_panel_from_daily(daily_frame()).set_index(["permno", "month"])
    assert np.isnan(panel.loc[(2, pd.Timestamp("2000-01-31")), "ret"])
