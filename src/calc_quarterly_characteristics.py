"""Quarterly accounting characteristics for Kozak et al. (2020).

Implements valuem, sue, roe, rome and roa using Compustat
quarterly fundamentals and CRSP monthly market equity.

Reporting dates determine when accounting information becomes
available. Missing or invalid reporting dates use a conservative
six-month lag from fiscal quarter-end.

For SUE, we follow the authors' prose definition using seasonal
EPS changes rather than their alternative displayed IBQ formula.
"""

import numpy as np
import pandas as pd

IMPLEMENTED = ["valuem", "sue", "roe", "rome", "roa"]


def safe_ratio(numerator, denominator):
    """Divide by positive denominators, excluding invalid values."""
    return (numerator / denominator.where(
        denominator > 0
    )).replace([np.inf, -np.inf], np.nan)


def prepare_quarterly(quarterly):
    """Prepare quarterly fundamentals and consecutive-quarter lags.

    Parameters
    ----------
    quarterly : pd.DataFrame
        Compustat quarterly fundamentals.

    Returns
    -------
    pd.DataFrame
        Quarterly fundamentals with book equity, lagged assets,
        lagged book equity, SUE and information availability dates.
    """
    q = quarterly.copy()
    q = q.sort_values(["gvkey", "datadate"])
    q = q.drop_duplicates(
        ["gvkey", "fyearq", "fqtr"], keep="last"
    )

    q["quarter"] = q["fyearq"] * 4 + q["fqtr"]

    numeric = [
        "ibq", "epspxq", "atq", "seqq",
        "ceqq", "pstkq", "txditcq"
    ]
    q[numeric] = q[numeric].astype(float)

    equity = q["seqq"].fillna(
        q["ceqq"] + q["pstkq"].fillna(0)
    )

    q["beq"] = (
        equity
        + q["txditcq"].fillna(0)
        - q["pstkq"].fillna(0)
    )

    valid_rdq = (
        q["rdq"].notna()
        & (q["rdq"] >= q["datadate"])
    )

    q["available_date"] = q["rdq"].where(
        valid_rdq,
        q["datadate"] + pd.DateOffset(months=6)
    )

    grouped = q.groupby("gvkey", sort=False)

    consecutive = (
        q["quarter"] - grouped["quarter"].shift(1)
    ) == 1

    q["beq_lag"] = grouped["beq"].shift(1).where(
        consecutive
    )

    q["atq_lag"] = grouped["atq"].shift(1).where(
        consecutive
    )

    annual_gap = (
        q["quarter"] - grouped["quarter"].shift(4)
    ) == 4

    q["eps_change"] = (
        q["epspxq"] - grouped["epspxq"].shift(4)
    ).where(annual_gap)

    q["eps_std"] = q.groupby("gvkey")[
        "eps_change"
    ].transform(
        lambda x: x.shift(1).rolling(
            8, min_periods=8
        ).std()
    )

    q["sue"] = safe_ratio(
        q["eps_change"], q["eps_std"]
    )

    q["roe"] = safe_ratio(q["ibq"], q["beq_lag"])
    q["roa"] = safe_ratio(q["ibq"], q["atq_lag"])

    # Require lagged accounting inputs to be available.
    lag_available = grouped["available_date"].shift(1)

    known_lag = (
        lag_available <= q["available_date"]
    )

    q["beq_lag"] = q["beq_lag"].where(known_lag)
    q["atq_lag"] = q["atq_lag"].where(known_lag)
    q["roe"] = q["roe"].where(known_lag)
    q["roa"] = q["roa"].where(known_lag)

    # SUE uses information from the previous twelve quarters.
    known_history = pd.Series(True, index=q.index)

    for lag in range(1, 13):
        known_history &= (
            grouped["available_date"].shift(lag)
            <= q["available_date"]
        )
        known_history &= (
            q["quarter"]
            - grouped["quarter"].shift(lag)
            == lag
        ).fillna(False)

    q["sue"] = q["sue"].where(known_history)

    return q


def quarterly_ratios(aligned):
    """Calculate the five quarterly anomaly characteristics.

    Parameters
    ----------
    aligned : pd.DataFrame
        Point-in-time aligned quarterly fundamentals and market
        equity in millions of dollars.

    Returns
    -------
    pd.DataFrame
        Five anomaly characteristics on the input index.
    """
    result = pd.DataFrame(index=aligned.index)

    result["valuem"] = safe_ratio(
        aligned["beq_lag"], aligned["me"]
    )

    result["sue"] = aligned["sue"]
    result["roe"] = aligned["roe"]

    result["rome"] = safe_ratio(
        aligned["ibq"], aligned["me_lag3"]
    )

    result["roa"] = aligned["roa"]

    return result[IMPLEMENTED]


def align_quarterly(index, quarterly, links, market_equity):
    """Align quarterly fundamentals to monthly portfolio formation dates.

    Uses historical CCM links and backward information-date matching.
    Market equity is converted from dollars to millions of dollars.

    Parameters
    ----------
    index : pd.MultiIndex
        Formation dates and CRSP permnos.
    quarterly : pd.DataFrame
        Output of prepare_quarterly.
    links : pd.DataFrame
        Historical CRSP-Compustat linking table.
    market_equity : pd.DataFrame
        Wide monthly market equity panel.

    Returns
    -------
    pd.DataFrame
        Quarterly characteristics indexed by date and permno.
    """
    links = links.loc[
        links["linktype"].isin(["LC", "LU"])
        & links["linkprim"].isin(["P", "C"])
    ].dropna(subset=["permno"]).copy()

    links["permno"] = links["permno"].astype(int)

    q = quarterly.merge(links, on="gvkey")

    q = q.loc[
        (q["datadate"] >= q["linkdt"])
        & (
            q["linkenddt"].isna()
            | (q["datadate"] <= q["linkenddt"])
        )
    ].copy()

    q["available_date"] = (
        q["available_date"] + pd.offsets.MonthEnd(0)
    )

    q = q.sort_values(
        ["available_date", "datadate", "linkprim"]
    ).drop_duplicates(
        ["permno", "available_date"], keep="last"
    )

    left = index.to_frame(index=False)
    left["permno"] = left["permno"].astype(int)

    aligned = pd.merge_asof(
        left.sort_values("date"),
        q.sort_values("available_date"),
        left_on="date",
        right_on="available_date",
        by="permno",
        direction="backward",
        tolerance=pd.Timedelta(days=365)
    )

    valid_link = (
        aligned["linkenddt"].isna()
        | (aligned["date"] <= aligned["linkenddt"])
    )

    columns = ["beq_lag", "ibq", "sue", "roe", "roa"]
    aligned.loc[~valid_link, columns] = np.nan

    aligned = aligned.set_index(["date", "permno"])

    market_equity = market_equity.reindex(
        pd.date_range(
            market_equity.index.min(),
            market_equity.index.max(),
            freq="ME"
        )
    )

    me = market_equity.stack()
    me.index.names = ["date", "permno"]

    lagged_me = market_equity.shift(3).stack()
    lagged_me.index.names = ["date", "permno"]

    aligned["me"] = me.reindex(aligned.index) / 1e6
    aligned["me_lag3"] = (
        lagged_me.reindex(aligned.index) / 1e6
    )

    return quarterly_ratios(aligned).reindex(index)
