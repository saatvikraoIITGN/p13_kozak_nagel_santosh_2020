"""Anomaly characteristics that need only CRSP price, return and volume data.

Definitions follow the authors' own documentation of the 50 anomalies
(https://serhiykozak.com/data/anom_doc.pdf, "Anomaly definitions from Kozak
et al. (2020)..."). Characteristics are used as defined, long the high values
(no sign flips), which is how the authors' portfolios are signed (Internet
Appendix, Table 1).

Month convention. The documentation indexes months from the month in which the
return is earned, ``t``, so ``r_{t-1}`` is the previous month's return. Here a
characteristic is computed at a *formation month* ``m`` (a month end) and is
applied to the returns of month ``m + 1``, so ``t = m + 1`` and ``r_{t-l}`` is
the return of month ``m + 1 - l``. In the functions below ``ret`` is a wide
frame (month x permno) of monthly returns and ``ret.shift(k)`` is the return of
month ``m - k``, so ``r_{t-l}`` is ``ret.shift(l - 1)``.

Implemented here (name: definition, in the authors' notation):

- ``strev``: r_{t-1}, the previous month's return.
- ``mom``: cumulative return over r_{t-7}..r_{t-2} (6 months, skipping one).
- ``mom12``: cumulative return over r_{t-12}..r_{t-2} (11 months, skipping one).
- ``momrev``: cumulative return over r_{t-19}..r_{t-14}.
- ``lrrev``: cumulative return over r_{t-60}..r_{t-13}.
- ``season``: average of r_{t-12}, r_{t-24}, ..., r_{t-60}; at least one needed.
- ``size``: market equity at the end of the most recent June (annual).
- ``price``: log of the month-end price.
- ``ciss``: log(ME_{t-13} / ME_{t-60}) minus the sum of log returns r_{t-60}..r_{t-13}.
- ``shvol``: average monthly volume of the last three months over shares outstanding.

Not here: ``age`` (needs each stock's CRSP listing date, which is before our
daily sample starts), ``nissa``/``nissm`` (need split-adjusted shares),
``ivol`` and ``beta`` (daily regressions), the industry anomalies (need
Fama-French 49 industries), and everything that needs Compustat.

Cumulative returns are compounded (buy-and-hold); the documentation writes a
sum of returns for some of them, which is a monotone-equivalent approximation
for ranking; the choice is checked against the authors' posted portfolios.
"""

import numpy as np
import pandas as pd


def wide(panel, column):
    """Pivot a long monthly panel to month x permno."""
    return panel.pivot(index="month", columns="permno", values=column).sort_index()


def cumulative_return(ret, first_lag, last_lag, min_obs=None):
    """Compounded return over r_{t-last_lag}..r_{t-first_lag} (authors' lags).

    ``first_lag`` is the most recent month and ``last_lag`` the oldest, in the
    documentation's indexing. All months must be present unless ``min_obs`` is
    given as a minimum number of observed months. Computed as a rolling sum of
    log returns, which needs memory for one copy of the panel rather than one
    per month in the window.
    """
    window = last_lag - first_lag + 1
    needed = window if min_obs is None else min_obs
    logs = np.log1p(ret).shift(first_lag - 1)  # r_{t-l} is ret.shift(l - 1)
    return np.expm1(logs.rolling(window, min_periods=needed).sum())


def strev(ret):
    """r_{t-1}: the return of the month that just ended."""
    return ret.copy()


def mom(ret):
    """6-month momentum: r_{t-7}..r_{t-2}."""
    return cumulative_return(ret, 2, 7)


def mom12(ret):
    """12-month momentum, skipping the latest month: r_{t-12}..r_{t-2}."""
    return cumulative_return(ret, 2, 12)


def momrev(ret):
    """Momentum-reversal: buy-and-hold return r_{t-19}..r_{t-14}."""
    return cumulative_return(ret, 14, 19)


def lrrev(ret):
    """Long-run reversal: r_{t-60}..r_{t-13} (the authors' 'cumulative returns')."""
    return cumulative_return(ret, 13, 60)


def season(ret):
    """Average return in the same calendar month over the previous five years.

    The month being predicted is ``t``; the same calendar month in prior years
    is ``t-12, t-24, ..., t-60``. At least one year of data is required.
    """
    total = None
    count = None
    for k in range(1, 6):
        lagged = ret.shift(12 * k - 1)
        total = lagged.fillna(0.0) if total is None else total + lagged.fillna(0.0)
        count = lagged.notna().astype(float) if count is None else count + lagged.notna()
    return (total / count).where(count > 0)


def size(me):
    """Market equity at the end of the most recent June, held fixed for a year.

    For formation month ``m`` the value is the June market equity of the same
    year if ``m`` is June or later, else of the previous year (the portfolio
    formed at the end of June applies to July).
    """
    months = me.index
    june_year = np.where(months.month >= 6, months.year, months.year - 1)
    june_dates = pd.to_datetime([f"{y}-06-30" for y in june_year])
    out = me.reindex(june_dates)
    out.index = months
    return out


def price(prc):
    """Log of the month-end price."""
    return np.log(prc.where(prc > 0))


def ciss(ret, me):
    """Composite issuance: log(ME_{t-13}/ME_{t-60}) - sum of log returns r_{t-60}..r_{t-13}."""
    me_recent = me.shift(12)  # ME_{t-13} is the month m - 12
    me_old = me.shift(59)  # ME_{t-60} is the month m - 59
    # sum of log returns over months m-12 .. m-59: a 48-month rolling sum of the series shifted by 12
    summed = np.log1p(ret).shift(12).rolling(48, min_periods=48).sum()
    return np.log(me_recent / me_old) - summed


def shvol(vol, shrout):
    """Average monthly volume of the last three months over current shares outstanding."""
    average = (vol + vol.shift(1) + vol.shift(2)) / 3.0
    complete = vol.notna() & vol.shift(1).notna() & vol.shift(2).notna()
    return (average / shrout).where(complete & (shrout > 0))


IMPLEMENTED = ["strev", "mom", "mom12", "momrev", "lrrev", "season", "size", "price", "ciss", "shvol"]


def price_characteristics(panel):
    """All CRSP-only characteristics for a long monthly panel.

    ``panel`` has columns ``month, permno, ret, me, prc, shrout, vol`` (see
    ``calc_monthly_panel.py``). Returns ``(characteristics, market_cap)``: a
    frame indexed by (formation month, permno) with one column per anomaly, and
    the month-end market cap Series on the same index for the size filter.
    """
    ret, me, prc = wide(panel, "ret"), wide(panel, "me"), wide(panel, "prc")
    vol, shrout = wide(panel, "vol"), wide(panel, "shrout")
    # Fill calendar gaps so shifts mean calendar months, not rows.
    months = pd.date_range(ret.index.min(), ret.index.max(), freq="ME")
    ret, me, prc, vol, shrout = (f.reindex(months) for f in (ret, me, prc, vol, shrout))
    frames = {
        "strev": strev(ret),
        "mom": mom(ret),
        "mom12": mom12(ret),
        "momrev": momrev(ret),
        "lrrev": lrrev(ret),
        "season": season(ret),
        "size": size(me),
        "price": price(prc),
        "ciss": ciss(ret, me),
        "shvol": shvol(vol, shrout),
    }
    # Keep only stock-months with a market cap; flatten with a mask rather than
    # stacking the whole months x permnos grid (which is mostly empty).
    mask = me.notna().to_numpy()
    rows, cols = np.nonzero(mask)
    index = pd.MultiIndex.from_arrays([months[rows], me.columns[cols]], names=["date", "permno"])
    characteristics = pd.DataFrame(
        {name: frame.to_numpy()[mask] for name, frame in frames.items()}, index=index
    )
    market_cap = pd.Series(me.to_numpy()[mask], index=index, name="market_cap")
    return characteristics, market_cap
