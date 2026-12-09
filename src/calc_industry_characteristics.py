"""Fama-French 49-industry anomaly characteristics."""

import re
from zipfile import ZipFile

import numpy as np
import pandas as pd

IMPLEMENTED = [
    "indmom", "indrrev", "indrrevlv", "indmomrev"
]


def load_industry_mapping(path):
    """Read the official Fama-French SIC industry definitions."""
    mapping = {}
    industry = None

    with ZipFile(path) as archive:
        content = archive.read(
            archive.namelist()[0]
        ).decode("latin-1")

    for line in content.splitlines():
        header = re.match(
            r"^\s*(\d{1,2})\s+[A-Za-z]", line
        )

        interval = re.match(
            r"^\s*(\d{4})-(\d{4})", line
        )

        if header:
            industry = int(header.group(1))

        elif interval and industry is not None:
            start, end = map(int, interval.groups())

            for sic in range(start, end + 1):
                mapping[sic] = industry

    assert len(set(mapping.values())) == 49

    return mapping


def industry_characteristics(panel, daily_chars, mapping):
    """Calculate industry momentum and relative reversal signals.

    Industry returns are value-weighted using prior-month market
    equity and prior-month industry membership.
    """
    p = panel.copy().rename(columns={"month": "date"})
    p = p.sort_values(["permno", "date"])

    p["industry"] = p["siccd"].map(mapping)

    previous = p[[
        "permno", "date", "me", "industry"
    ]].copy()

    previous["date"] += pd.offsets.MonthEnd(1)

    previous = previous.rename(columns={
        "me": "lagged_me",
        "industry": "lagged_industry"
    })

    p = p.merge(
        previous, on=["permno", "date"],
        how="left", validate="one_to_one"
    )

    valid = p.dropna(subset=[
        "ret", "lagged_me", "lagged_industry"
    ]).copy()

    valid = valid.loc[valid["lagged_me"] > 0]

    valid["weighted_return"] = (
        valid["ret"] * valid["lagged_me"]
    )

    industry_returns = valid.groupby([
        "date", "lagged_industry"
    ]).agg(
        weighted_return=("weighted_return", "sum"),
        total_me=("lagged_me", "sum")
    )

    industry_returns["industry_ret"] = (
        industry_returns["weighted_return"]
        / industry_returns["total_me"]
    )

    returns = industry_returns[
        "industry_ret"
    ].unstack().sort_index()

    returns = returns.reindex(pd.date_range(
        returns.index.min(),
        returns.index.max(),
        freq="ME"
    ))

    momentum = returns.rolling(
        6, min_periods=6
    ).sum()

    momentum = momentum.rank(axis=1, pct=True)

    returns.index.name = "date"
    returns.columns.name = "industry"

    momentum.index.name = "date"
    momentum.columns.name = "industry"

    p = p.merge(
        returns.stack().rename(
            "industry_ret"
        ).reset_index(),
        on=["date", "industry"], how="left"
    )

    p = p.merge(
        momentum.stack().rename(
            "indmom"
        ).reset_index(),
        on=["date", "industry"], how="left"
    )

    p["indrrev"] = p["ret"] - p["industry_ret"]

    p = p.set_index(["date", "permno"])

    p["ivol"] = daily_chars["ivol"].reindex(p.index)

    nyse_median = p.loc[
        p["exch"] == "N"
    ].groupby(level="date")["ivol"].median()

    threshold = p.index.get_level_values(
        "date"
    ).map(nyse_median)

    p["indrrevlv"] = p["indrrev"].where(
        p["ivol"] < threshold
    )

    # Aggregate low-volatility reversal within each industry.
    # Value weighting is an implementation assumption.
    low = p.dropna(subset=[
        "indrrevlv", "industry", "lagged_me"
    ]).reset_index()

    low = low.loc[low["lagged_me"] > 0].copy()

    low["weighted_reversal"] = (
        low["indrrevlv"] * low["lagged_me"]
    )

    aggregate = low.groupby(["date", "industry"]).agg(
        numerator=("weighted_reversal", "sum"),
        denominator=("lagged_me", "sum")
    )

    reversal = aggregate["numerator"] / aggregate["denominator"]

    reversal_rank = reversal.groupby(
        level="date"
    ).rank(pct=True)

    p = p.reset_index().merge(
        reversal_rank.rename("reversal_rank").reset_index(),
        on=["date", "industry"], how="left"
    ).set_index(["date", "permno"])

    p["indmomrev"] = (
        p["indmom"] + p["reversal_rank"]
    ).where(p["indrrevlv"].notna())

    return p[IMPLEMENTED].sort_index()
