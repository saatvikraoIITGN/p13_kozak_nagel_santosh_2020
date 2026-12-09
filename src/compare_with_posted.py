"""Compare our own-build portfolios with the authors' posted portfolios.

For each anomaly we report, over the dates both series cover, the correlation
of our daily portfolio returns with the authors' and the annualized mean return
of each (ours rescaled to the standard deviation of the authors' market excess
return, as the authors do). A definition that does not match the authors' shows
up as a low correlation; a sign error as a negative one.

Analysis only: construction is in ``build_portfolios.py`` and the
characteristic definitions in ``calc_price_characteristics.py``.
"""

from pathlib import Path

import pandas as pd

import build_portfolios as bp
import calc_monthly_panel as cmp_
import calc_price_characteristics as pcc
from reference_portfolios import load_author_anomaly_portfolios
from returns_table import MARKET_COLUMN, from_date_column

FREQ = 252


def annual_mean_percent(series):
    """Annualized mean of a daily return series, in percent."""
    return float(series.mean() * FREQ * 100)


def compare_portfolios(ours, posted):
    """Per-anomaly correlation and annualized means over the common dates.

    ``ours``: dates x ``r_<anomaly>`` frame of raw portfolio returns.
    ``posted``: the authors' returns table (with ``rme``). Our series are
    rescaled to the std of the posted ``rme`` over the same dates.
    """
    dates = ours.index.intersection(posted.index)
    market_std = posted.loc[dates, MARKET_COLUMN].std()
    rows = []
    for column in ours.columns:
        if column not in posted.columns:
            continue
        a, b = ours.loc[dates, column], posted.loc[dates, column]
        scaled = a / a.std() * market_std
        rows.append(
            {
                "anomaly": column[2:],
                "correlation": float(a.corr(b)),
                "mean_ours_pct": annual_mean_percent(scaled),
                "mean_posted_pct": annual_mean_percent(b),
                "days": len(dates),
            }
        )
    return pd.DataFrame(rows).set_index("anomaly")


def parquet_window_provider(years, loader):
    """Window function that reads one daily year at a time (low memory).

    ``loader(year, columns)`` returns the daily frame of that year.
    """
    cache = {}

    def year_frame(year):
        if year not in cache:
            cache.clear()
            cache[year] = loader(year, ["permno", "date", "ret"]).sort_values("date")
        return cache[year]

    def window(start, end):
        parts = []
        for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
            if year in years:
                frame = year_frame(year)
                parts.append(frame[(frame["date"] > start) & (frame["date"] <= end)])
        if not parts:
            return pd.DataFrame()
        chunk = pd.concat(parts)
        return chunk.pivot(index="date", columns="permno", values="ret")

    return window


def run(data_dir, years, posted_csv, first_formation="1973-10-31"):
    """Build the CRSP-only portfolios for ``years`` and compare with the posted ones."""
    data_dir = Path(data_dir)

    def loader(year, columns):
        path = data_dir / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
        return pd.read_parquet(path, columns=list(dict.fromkeys(columns)))

    panel = cmp_.build_monthly_panel(years, loader)
    chars, cap = pcc.price_characteristics(panel)
    dates = chars.index.get_level_values("date")
    keep = (dates >= pd.Timestamp(first_formation)) & (dates < pd.Timestamp(f"{max(years)}-12-31"))
    chars, cap = chars[keep], cap[keep]
    ours = bp.build_portfolio_returns(chars, cap, parquet_window_provider(set(years), loader))
    posted = from_date_column(load_author_anomaly_portfolios(posted_csv))
    return compare_portfolios(ours, posted), ours
