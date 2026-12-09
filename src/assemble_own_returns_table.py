"""Assemble the own-build portfolios into a validated returns table.

Takes the raw daily portfolio returns from the engine (``build_portfolios.py``),
the daily Fama-French factors (``pull_ff_daily.py``) and produces the returns
table (``returns_table.py``) that the estimator reads: portfolios rescaled to the
market's volatility, plus ``rme``, ``rf`` and ``mkt``.

Rescaling follows the authors (Internet Appendix, Table 1): every managed
portfolio is scaled to have the same standard deviation as the market's excess
return. The scale factors are computed over a fixed window (the paper's sample,
November 1973 to December 2017 by default) and then applied to the whole
series, so nothing after the window, including the COVID-19 period, enters the
scaling; the returns table is therefore usable in out-of-sample tests.
"""

import warnings

import numpy as np
import pandas as pd

from returns_table import MARKET_COLUMN, MKT_COLUMN, RF_COLUMN, validate_returns_table
from settings import config


def scale_factors(portfolios, market_excess, window):
    """Per-portfolio factors that make each portfolio's std over ``window`` equal the market's."""
    start, end = (pd.Timestamp(w) for w in window)
    in_window = portfolios.loc[(portfolios.index >= start) & (portfolios.index <= end)]
    market = market_excess.loc[in_window.index.intersection(market_excess.index)]
    stds = in_window.loc[market.index].std()
    if (stds == 0).any() or stds.isna().any():
        bad = list(stds[(stds == 0) | stds.isna()].index)
        raise ValueError(f"Portfolios with no variation in the scaling window: {bad[:5]}")
    return market.std() / stds


def assemble_returns_table(portfolios, ff_daily, window=None, drop_constant=False):
    """Validated returns table from raw portfolio returns and daily Fama-French factors.

    ``portfolios`` is dates x ``r_<name>`` (raw engine output); ``ff_daily`` has
    ``mktrf`` and ``rf``. Only dates present in both are kept. ``window`` is the
    (start, end) used for the scale factors (default: the paper's sample). A portfolio with
    no variation in that window cannot be scaled: by default this raises; with
    ``drop_constant=True`` such portfolios are dropped and a warning lists them.
    """
    if window is None:
        window = (config("PAPER_ANOMALY_START"), config("PAPER_END"))
    dates = portfolios.index.intersection(ff_daily.index)
    portfolios, ff = portfolios.loc[dates], ff_daily.loc[dates]
    if drop_constant:
        start, end = (pd.Timestamp(w) for w in window)
        stds = portfolios.loc[(portfolios.index >= start) & (portfolios.index <= end)].std()
        flat = list(stds[(stds == 0) | stds.isna()].index)
        if flat:
            warnings.warn(f"Dropping portfolios with no variation in the scaling window: {flat}", stacklevel=2)
            portfolios = portfolios.drop(columns=flat)
    factors = scale_factors(portfolios, ff["mktrf"], window)
    table = pd.DataFrame(index=dates)
    table[MARKET_COLUMN] = ff["mktrf"].astype("float64")
    table[RF_COLUMN] = ff["rf"].astype("float64")
    table[MKT_COLUMN] = table[MARKET_COLUMN] + table[RF_COLUMN]
    scaled = (portfolios * factors).astype("float64")
    table = pd.concat([table, scaled], axis=1)
    table.index = pd.DatetimeIndex(table.index, name="date")
    return validate_returns_table(table.sort_index())
