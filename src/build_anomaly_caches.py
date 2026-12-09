"""Generate supplemental and full anomaly characteristic caches."""

from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

from settings import config
from own_build import daily_loader, build_characteristics
from calc_monthly_panel import build_monthly_panel
from calc_share_characteristics import share_characteristics
from calc_industry_characteristics import (
    load_industry_mapping,
    industry_characteristics,
)
from calc_short_interest import build_short_interest


def build_share_cache(data_dir):
    """Generate share issuance and security age characteristics."""
    shares = pd.read_parquet(data_dir / "CRSP_monthly_shares.parquet")
    listing = pd.read_parquet(data_dir / "CRSP_listing_dates.parquet")

    result = share_characteristics(shares, listing)
    result.to_parquet(data_dir / "share_anomaly_characteristics.parquet")


def pull_industry_mapping(data_dir):
    """Download the Fama-French 49-industry SIC mapping."""
    url = (
        "https://mba.tuck.dartmouth.edu/pages/faculty/"
        "ken.french/ftp/Siccodes49.zip"
    )
    urlretrieve(url, data_dir / "Siccodes49.zip")


def build_industry_cache(data_dir, years):
    """Generate industry characteristics in five-year chunks."""
    mapping = load_industry_mapping(data_dir / "Siccodes49.zip")
    daily = pd.read_parquet(
        data_dir / "daily_anomaly_characteristics.parquet"
    )
    loader = daily_loader(data_dir)
    pieces = []

    for start in range(min(years), max(years) + 1, 5):
        end = min(start + 4, max(years))

        panel = build_monthly_panel(
            list(range(max(min(years), start - 1), end + 1)),
            loader,
        )

        result = industry_characteristics(panel, daily, mapping)
        dates = result.index.get_level_values("date")

        pieces.append(result.loc[
            (dates.year >= start) & (dates.year <= end)
        ])

    result = pd.concat(pieces).sort_index()
    assert result.index.is_unique

    result.to_parquet(
        data_dir / "industry_anomaly_characteristics.parquet"
    )


def build_full_cache(data_dir, years):
    """Combine all 50 anomaly characteristics."""
    chars, cap = build_characteristics(
        data_dir,
        years,
        first_formation="1973-10-31",
        extended=True,
    )

    assert chars.shape[1] == 50
    assert chars.index.is_unique
    assert chars.index.equals(cap.index)

    chars.to_parquet(data_dir / "anomaly50_characteristics.parquet")
    cap.to_frame("market_cap").to_parquet(
        data_dir / "anomaly50_market_cap.parquet"
    )


def build_daily_cache(data_dir, years):
    """Generate monthly idiosyncratic volatility and market beta."""
    from calc_daily_characteristics import build_daily_characteristics
    from pull_CRSP_daily import load_CRSP_daily_index
    from pull_ff_daily import load_ff_daily

    factors = load_ff_daily(data_dir).reset_index()
    market = load_CRSP_daily_index(data_dir)

    result = build_daily_characteristics(
        years,
        daily_loader(data_dir),
        factors,
        market,
    )

    assert result.index.is_unique

    result.to_parquet(
        data_dir / "daily_anomaly_characteristics.parquet"
    )
