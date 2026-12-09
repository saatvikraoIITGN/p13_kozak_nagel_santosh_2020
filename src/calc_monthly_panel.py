"""Clean the CRSP daily file into a monthly stock panel (data cleaning only).

The characteristic definitions in ``calc_price_characteristics.py`` work on
monthly data (monthly returns, month-end market cap, monthly volume). This
module produces that panel from the daily files written by
``pull_CRSP_daily.py`` (one parquet per year), processing one year at a time so
memory stays small. It applies no research filters: the paper's size filter is
applied later, in the portfolio engine.

One row per (permno, month). Columns:

- ``month``: calendar month end (Timestamp).
- ``ret``: compounded daily return over the month (NaN if no daily return).
- ``me``: market cap at the last observation of the month (dollars).
- ``prc``: price at the last observation of the month (absolute value).
- ``shrout``: shares outstanding at the last observation (shares).
- ``vol``: shares traded in the month (sum of daily volume).
- ``n_days``: number of trading days observed.
- ``siccd``, ``exch``: SIC code and primary exchange at the last observation.
"""

import numpy as np
import pandas as pd

DAILY_COLUMNS = ["permno", "date", "ret", "prc", "vol", "market_cap", "shrout", "primaryexch", "siccd"]


def monthly_panel_from_daily(daily):
    """Aggregate one chunk of daily stock rows to one row per (permno, month)."""
    daily = daily.sort_values(["permno", "date"]).copy()
    daily["month"] = daily["date"] + pd.offsets.MonthEnd(0)
    daily["gross"] = 1.0 + daily["ret"]
    daily["prc"] = daily["prc"].abs()
    grouped = daily.groupby(["permno", "month"], sort=True)
    panel = grouped.agg(
        ret=("gross", lambda g: g.prod(skipna=True) - 1.0 if g.notna().any() else np.nan),
        me=("market_cap", "last"),
        prc=("prc", "last"),
        shrout=("shrout", "last"),
        vol=("vol", "sum"),
        n_days=("date", "count"),
        siccd=("siccd", "last"),
        exch=("primaryexch", "last"),
    )
    return panel.reset_index()


def build_monthly_panel(years, loader):
    """Monthly panel over ``years``; ``loader(year, columns)`` reads one daily year.

    A month never spans two year files, so each year aggregates independently.
    """
    pieces = [monthly_panel_from_daily(loader(year, DAILY_COLUMNS)) for year in years]
    return pd.concat(pieces, ignore_index=True)
