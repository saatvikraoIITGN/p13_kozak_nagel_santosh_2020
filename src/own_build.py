"""Build the own-build anomaly portfolios from CRSP and Compustat and compare them.

Composes the pieces: the monthly CRSP panel (``calc_monthly_panel``), the
CRSP-only characteristics (``calc_price_characteristics``), the Compustat
annual characteristics (``calc_compustat_panel``,
``calc_compustat_characteristics``), the portfolio engine
(``build_portfolios``), and the comparison with the authors' posted portfolios
(``compare_with_posted``). Analysis driver only; the work is in those modules.

The daily stock returns are read one year at a time so memory stays small.
"""

from pathlib import Path

import numpy as np
import pandas as pd

import build_portfolios as bp
import calc_compustat_characteristics as cchar
import calc_compustat_panel as cpanel
import calc_monthly_panel as cmp_
import calc_price_characteristics as pcc
from compare_with_posted import compare_portfolios, parquet_window_provider
from reference_portfolios import load_author_anomaly_portfolios
from returns_table import from_date_column

COMPUSTAT_ANNUAL = "Compustat_annual_anomalies.parquet"
LINK_TABLE = "CRSP_Comp_Link_Table.parquet"


def daily_loader(data_dir):
    """``loader(year, columns)`` reading one daily CRSP parquet year."""
    data_dir = Path(data_dir)

    def loader(year, columns):
        path = data_dir / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
        return pd.read_parquet(path, columns=list(dict.fromkeys(columns)))

    return loader


def compustat_characteristics(data_dir, panel, price_chars, chunk_months=60):
    """Compustat-annual characteristics on the same (date, permno) index as ``price_chars``.

    Every step is computed per formation date, so the index is processed in
    chunks of ``chunk_months`` months to bound memory (an aligned frame for the
    whole sample has millions of rows and dozens of columns).
    """
    data_dir = Path(data_dir)
    annual = cpanel.annual_panel(pd.read_parquet(data_dir / COMPUSTAT_ANNUAL))
    linked = cpanel.add_lags(cpanel.link_to_permno(annual, pd.read_parquet(data_dir / LINK_TABLE)))
    me_dec = cpanel.december_market_equity(pcc.wide(panel, "me"))
    dates = price_chars.index.get_level_values("date")
    months = np.sort(dates.unique())
    pieces = []
    for start in range(0, len(months), chunk_months):
        chunk = months[start : start + chunk_months]
        index = price_chars.index[dates.isin(chunk)]
        aligned = cpanel.align_to_formation(index, linked, me_dec)
        pieces.append(cchar.annual_characteristics(aligned, mom=price_chars.loc[index, "mom"]))
    return pd.concat(pieces)


def build_characteristics(data_dir, years, first_formation="1973-10-31", compustat=True):
    """Characteristics and market cap on (formation month, permno) for formation months in range."""
    panel = cmp_.build_monthly_panel(years, daily_loader(data_dir))
    price_chars, cap = pcc.price_characteristics(panel)
    dates = price_chars.index.get_level_values("date")
    keep = (dates >= pd.Timestamp(first_formation)) & (dates < pd.Timestamp(f"{max(years)}-12-31"))
    price_chars, cap = price_chars[keep], cap[keep]
    chars = price_chars
    if compustat:
        chars = price_chars.join(compustat_characteristics(data_dir, panel, price_chars))
    return chars, cap


def run(data_dir, years, posted_csv, first_formation="1973-10-31", compustat=True):
    """Build portfolios for ``years`` and compare each with the authors' posted portfolio."""
    chars, cap = build_characteristics(data_dir, years, first_formation, compustat)
    window = parquet_window_provider(set(years), daily_loader(data_dir))
    ours = bp.build_portfolio_returns(chars, cap, window)
    posted = from_date_column(load_author_anomaly_portfolios(posted_csv))
    return compare_portfolios(ours, posted), ours, chars
