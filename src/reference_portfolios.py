"""Load the SCS daily anomaly portfolio data as a replication benchmark.

The reference CSV is published in https://github.com/serhiykozak/SCS.
"""

from pathlib import Path

import pandas as pd

EXPECTED_ANOMALY_PORTFOLIO_COUNT = 50
MIN_COMPLETE_OBSERVATION_SHARE = 0.75
REQUIRED_PREFIX_COLUMNS = ("date", "rme", "re_ew")


def load_author_anomaly_portfolios(path: Path | str) -> pd.DataFrame:
    """Load the SCS daily managed-portfolio CSV for reference comparisons.

    The source file contains a date, market excess return (``rme``), an
    equal-weighted market return (``re_ew``), and 50 anomaly-portfolio returns.
    As in the authors' loader, observations missing any portfolio return are
    dropped, and the input must retain strictly more than 75% of its rows.
    The returned frame contains the date, market excess return, and 50
    anomaly-portfolio returns; ``re_ew`` is not an estimator input. Missing
    ``rme`` values are preserved because the authors' completeness filter does
    not include that column.
    """
    data = pd.read_csv(path)

    if (
        len(data.columns) < len(REQUIRED_PREFIX_COLUMNS)
        or tuple(data.columns[: len(REQUIRED_PREFIX_COLUMNS)])
        != REQUIRED_PREFIX_COLUMNS
    ):
        raise ValueError(
            "Expected CSV columns to begin with 'date', 'rme', and 're_ew'."
        )

    portfolio_columns = list(data.columns[len(REQUIRED_PREFIX_COLUMNS) :])
    if len(portfolio_columns) != EXPECTED_ANOMALY_PORTFOLIO_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_ANOMALY_PORTFOLIO_COUNT} anomaly portfolios; "
            f"found {len(portfolio_columns)}."
        )
    if not data.columns.is_unique:
        raise ValueError("CSV column names must be unique.")
    if data.empty:
        raise ValueError("The portfolio file contains no observations.")

    data["date"] = pd.to_datetime(data["date"], format="%m/%d/%Y", errors="raise")
    if data["date"].duplicated().any():
        raise ValueError("Portfolio dates must be unique.")

    return_columns = ["rme", "re_ew", *portfolio_columns]
    data[return_columns] = data[return_columns].apply(pd.to_numeric, errors="raise")

    complete = data[["re_ew", *portfolio_columns]].notna().all(axis=1)
    if complete.sum() <= MIN_COMPLETE_OBSERVATION_SHARE * len(data):
        raise ValueError(
            "More than 25% of observations would be dropped for missing "
            "portfolio returns."
        )

    return data.loc[complete, ["date", "rme", *portfolio_columns]].reset_index(
        drop=True
    )
