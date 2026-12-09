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
import calc_quarterly_characteristics as qcc
from assemble_own_returns_table import assemble_returns_table
from compare_with_posted import compare_portfolios, parquet_window_provider
from pull_ff_daily import load_ff_daily
from reference_portfolios import load_author_anomaly_portfolios
from returns_table import from_date_column, returns_table_path, save_returns_table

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


def build_characteristics(
    data_dir, years, first_formation="1973-10-31", compustat=True, chunk_years=8, warmup_years=6, extended=False
):
    """Characteristics and market cap on (formation month, permno) for formation months in range.

    Built in chunks of ``chunk_years`` formation years, each loading ``warmup_years`` earlier
    years of data so that the 60-month characteristics and the December market equity used by the
    accounting ratios see their full history. The result does not depend on the chunk size (tested);
    chunking keeps the working set to a fraction of the full 45-year months x stocks grid.
    """
    first_formation = pd.Timestamp(first_formation)
    last_year = max(years)
    end_exclusive = pd.Timestamp(f"{last_year}-12-31")
    loader = daily_loader(data_dir)
    data_dir = Path(data_dir)

    if extended:
        if not compustat:
            raise ValueError("Extended build requires Compustat.")

        cached = [
            pd.read_parquet(data_dir / filename)
            for filename in [
                "daily_anomaly_characteristics.parquet",
                "share_anomaly_characteristics.parquet",
                "industry_anomaly_characteristics.parquet",
                "short_interest_characteristic.parquet",
            ]
        ]

        quarterly = qcc.prepare_quarterly(
            pd.read_parquet(
                data_dir / "Compustat_quarterly_anomalies.parquet"
            )
        )

        links = pd.read_parquet(data_dir / LINK_TABLE)

    chars_parts, cap_parts = [], []
    for start in range(first_formation.year, last_year + 1, chunk_years):
        end = min(start + chunk_years - 1, last_year)
        load_years = [y for y in years if start - warmup_years <= y <= end]
        panel = cmp_.build_monthly_panel(load_years, loader)
        price_chars, cap = pcc.price_characteristics(panel)
        dates = price_chars.index.get_level_values("date")
        keep = (
            (dates >= max(first_formation, pd.Timestamp(f"{start}-01-01")))
            & (dates <= pd.Timestamp(f"{end}-12-31"))
            & (dates < end_exclusive)
        )
        price_chars, cap = price_chars[keep], cap[keep]
        chars = price_chars
        if compustat:
            chars = price_chars.join(compustat_characteristics(data_dir, panel, price_chars))
        if extended:
            for extra in cached:
                chars = chars.join(
                    extra.reindex(chars.index)
                )

            quarterly_chars = qcc.align_quarterly(
                chars.index,
                quarterly,
                links,
                pcc.wide(panel, "me")
            )

            chars = chars.join(quarterly_chars)

            assert chars.columns.is_unique
            assert chars.shape[1] == 50, chars.columns.tolist()

            print(
                f"Completed {start}-{end}: "
                f"{chars.shape[1]} characteristics",
                flush=True
            )

        chars_parts.append(chars)
        cap_parts.append(cap)
        del panel, price_chars, cap, chars
    return pd.concat(chars_parts), pd.concat(cap_parts)


def run(data_dir, years, posted_csv, first_formation="1973-10-31", compustat=True):
    """Build portfolios for ``years`` and compare each with the authors' posted portfolio."""
    chars, cap = build_characteristics(data_dir, years, first_formation, compustat)
    window = parquet_window_provider(set(years), daily_loader(data_dir))
    ours = bp.build_portfolio_returns(chars, cap, window)
    posted = from_date_column(load_author_anomaly_portfolios(posted_csv))
    return compare_portfolios(ours, posted), ours, chars


def build_returns_table(data_dir, years, first_formation="1973-10-31", window=None, save=True):
    """Build the own-build returns table for ``years`` and (optionally) save it as parquet.

    Characteristics (chunked) -> portfolio engine -> rescaled to market volatility over the
    paper sample, with ``rme``/``rf``/``mkt`` from the daily Fama-French factors. Saved to
    ``returns_anom50_own_daily.parquet`` in ``data_dir`` (the file holds the portfolios built
    so far, not necessarily all 50).
    """
    chars, cap = build_characteristics(data_dir, years, first_formation)
    window_fn = parquet_window_provider(set(years), daily_loader(data_dir))
    raw = bp.build_portfolio_returns(chars, cap, window_fn)
    table = assemble_returns_table(raw, load_ff_daily(data_dir), window, drop_constant=True)
    if save:
        save_returns_table(table, returns_table_path("anom50", "own", "daily", data_dir=data_dir))
    return table


if __name__ == "__main__":
    import sys

    from settings import config

    data_dir = Path(config("DATA_DIR"))
    last = int(sys.argv[1]) if len(sys.argv) > 1 else config("END_DATE").year
    build_returns_table(data_dir, list(range(config("START_DATE").year + 12, last + 1)))
