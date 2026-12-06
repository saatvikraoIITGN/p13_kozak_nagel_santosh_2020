"""Turn stock characteristics into characteristic-managed portfolio returns.

This is the portfolio-construction engine of Kozak, Nagel, and Santosh (2020),
Section 3.3 and Section 5. It takes a stock-by-month panel of characteristics
and daily stock returns and produces a returns table (``returns_table.py``).
It contains no characteristic definitions (those are in the characteristic
modules) and no estimation.

Steps, with the paper's equations
---------------------------------
1. **Size filter.** At each formation date drop stocks whose market cap is
   below 0.01% of the aggregate market cap of the stocks in the sample.
2. **Rank transform (Eq. 31).** For each characteristic, rank the stocks that
   have it (ties get the average rank) and divide by ``n_t + 1``.
3. **Normalize (Eq. 32).** Center cross-sectionally and divide by the sum of
   absolute deviations, so the long and short sides each hold 0.5 and the net
   position is zero whatever the number of stocks. A missing characteristic is
   replaced by the mean, which is zero after centering.
4. **Interactions and powers (Eq. 33).** The product of two normalized
   characteristics, re-centered and re-scaled with the same rule (not re-ranked).
   Squares and cubes are the product of a characteristic with itself. With
   ``n = 50`` this gives ``50 + 1,275 + 50 = 1,375`` portfolios.
5. **Daily returns.** Weights are set at month end and drift within the next
   month as a buy-and-hold position: the day-``d`` portfolio return is
   ``sum_s w_s * (cumulative return of s through d-1) * r_s,d``. Missing daily
   stock returns count as zero.

Characteristics must already be lagged appropriately by the caller: the value
used at formation date ``t`` is information available at ``t`` and is applied
to returns after ``t``.
"""

import itertools

import numpy as np
import pandas as pd

from returns_table import cube_name, interaction_name, portfolio_name, square_name

SIZE_FILTER_SHARE = 0.0001  # 0.01% of aggregate market capitalization


# --------------------------------------------------------------------------
# Cross-sectional transforms (one formation date)
# --------------------------------------------------------------------------
def size_filter_index(market_cap, share=SIZE_FILTER_SHARE):
    """Index of stocks whose market cap is at least ``share`` of the aggregate.

    ``market_cap`` is a Series over all stocks at one formation date; stocks
    with a missing market cap are excluded.
    """
    market_cap = pd.Series(market_cap, dtype=float)
    return market_cap.index[market_cap >= share * market_cap.sum()]


def rank_transform(values):
    """Eq. (31): average ranks of the non-missing values divided by ``n + 1``.

    Missing values stay missing; ``n`` counts the non-missing values.
    """
    values = pd.Series(values, dtype=float)
    n = values.notna().sum()
    return (values.rank(method="average") / (n + 1)).to_numpy()


def normalize_cross_section(values):
    """Eq. (32): center, divide by the sum of absolute deviations, missing -> 0.

    The result sums to zero with absolute values summing to one (unless every
    value is equal or missing, in which case it is all zeros).
    """
    values = np.asarray(values, dtype=float)
    present = ~np.isnan(values)
    out = np.zeros_like(values)
    if present.sum() == 0:
        return out
    deviations = values[present] - values[present].mean()
    scale = np.abs(deviations).sum()
    if scale > 0:
        out[present] = deviations / scale
    return out


def characteristic_weights(characteristics):
    """Rank-transform and normalize every column of a stocks x characteristics frame."""
    out = {}
    for column in characteristics.columns:
        out[column] = normalize_cross_section(rank_transform(characteristics[column]))
    return pd.DataFrame(out, index=characteristics.index)


def interaction_weights(weights, include_cubes=True):
    """Eq. (33) weights for all pairs (squares included) and cubes of ``weights``.

    ``weights`` is a stocks x anomalies frame of normalized weights whose
    columns are anomaly names. Each new column is the product of the underlying
    weights, re-centered and re-normalized with :func:`normalize_cross_section`.
    Column names follow the returns-table convention (``r_<a>_x_<b>`` with the
    names sorted, ``r_<a>_sq``, ``r_<a>_cu``).
    """
    anomalies = list(weights.columns)
    out = {}
    for a, b in itertools.combinations_with_replacement(anomalies, 2):
        product = weights[a].to_numpy() * weights[b].to_numpy()
        name = square_name(a) if a == b else interaction_name(a, b)
        out[name] = normalize_cross_section(product)
    if include_cubes:
        for a in anomalies:
            out[cube_name(a)] = normalize_cross_section(weights[a].to_numpy() ** 3)
    return pd.DataFrame(out, index=weights.index)


# --------------------------------------------------------------------------
# Daily returns of buy-and-hold portfolios
# --------------------------------------------------------------------------
def buy_and_hold_returns(weights, daily_returns):
    """Daily portfolio returns of weights set at the start of the period.

    ``weights``: stocks x portfolios (set at formation). ``daily_returns``:
    days x stocks for the holding month, columns aligned with ``weights.index``.
    Weights drift with each stock's cumulative return; missing returns are 0.
    Returns a days x portfolios frame.
    """
    returns = daily_returns.reindex(columns=weights.index).fillna(0.0).to_numpy()
    cumulative_before = np.vstack(
        [np.ones(returns.shape[1]), np.cumprod(1.0 + returns, axis=0)[:-1]]
    )
    effective = returns * cumulative_before
    return pd.DataFrame(
        effective @ weights.to_numpy(), index=daily_returns.index, columns=weights.columns
    )


# --------------------------------------------------------------------------
# Whole-sample construction
# --------------------------------------------------------------------------
def long_returns_window_provider(long_returns):
    """Window function over a long daily return table, pivoting one month at a time.

    ``long_returns`` has columns ``date``, ``permno``, ``ret`` and must be
    sorted by ``date``. The returned function maps ``(start, end)`` (start
    exclusive, end inclusive) to a dates x permnos frame, so the full
    dates x permnos matrix (gigabytes for a 45-year daily sample) is never built.
    """
    dates = long_returns["date"].to_numpy()

    def window(start, end):
        lo = np.searchsorted(dates, np.datetime64(start), side="right")
        hi = np.searchsorted(dates, np.datetime64(end), side="right")
        chunk = long_returns.iloc[lo:hi]
        return chunk.pivot(index="date", columns="permno", values="ret")

    return window


def build_portfolio_returns(characteristics, market_cap, daily_returns, interactions=False):
    """Daily returns of characteristic-managed portfolios over many months.

    ``characteristics``: frame indexed by (formation_date, permno), one column
    per anomaly (values known at formation). ``market_cap``: Series with the
    same index. ``daily_returns``: either a dates x permnos frame of simple
    returns, or a window function ``(start, end) -> frame`` such as the one from
    :func:`long_returns_window_provider`.

    Each formation date's weights apply to the trading days after it, up to and
    including the next formation date. After the final formation date the
    window is the following calendar month (window function) or the rest of
    the data (frame). Returns a dates x portfolios frame; columns are
    ``r_<anomaly>`` plus interaction columns if ``interactions`` is True.
    """
    formation_dates = sorted(characteristics.index.get_level_values(0).unique())
    pieces = []
    for i, date in enumerate(formation_dates):
        chars = characteristics.loc[date]
        eligible = size_filter_index(market_cap.loc[date])
        chars = chars.loc[chars.index.intersection(eligible)]
        weights = characteristic_weights(chars)
        weights.columns = [portfolio_name(c) for c in weights.columns]
        if interactions:
            base = weights.rename(columns=lambda c: c[len("r_") :])
            weights = pd.concat([weights, interaction_weights(base)], axis=1)
        if i + 1 < len(formation_dates):
            end = formation_dates[i + 1]
        elif callable(daily_returns):
            end = date + pd.offsets.MonthEnd(1)
        else:
            end = daily_returns.index.max()
        if callable(daily_returns):
            window = daily_returns(date, end)
        else:
            window = daily_returns.loc[(daily_returns.index > date) & (daily_returns.index <= end)]
        if window.empty:
            continue
        pieces.append(buy_and_hold_returns(weights, window))
    result = pd.concat(pieces)
    result.index.name = "date"  # the returns-table convention
    return result
