"""Pull CRSP listing dates and split-adjusted monthly shares outstanding.

Two anomalies need information the daily file does not carry:

- ``age`` = log(1 + months since the stock first appeared in CRSP). Our daily
  sample starts in 1972, long after many stocks were listed, so the first
  month of each permno comes from the full CRSP monthly file.
- ``nissa`` and ``nissm`` are changes in shares outstanding *excluding* stock
  splits and dividends, so shares are multiplied by CRSP's cumulative factor to
  shares (``mthcumfacshr``).

Both come from ``crspm.msf_v2`` (CIZ format); see ``pull_CRSP_stock.py``.
"""

from pathlib import Path

import pandas as pd

from settings import config
from wrds_outputs import CRSP_LISTING_FILE, CRSP_MONTHLY_SHARES_FILE

DATA_DIR = Path(config("DATA_DIR"))

LISTING_QUERY = """
    SELECT permno, MIN(mthcaldt) AS first_month, MAX(mthcaldt) AS last_month
    FROM crspm.msf_v2
    GROUP BY permno
"""

SHARES_QUERY = """
    SELECT permno, mthcaldt AS month, shrout, mthcumfacshr AS cfacshr
    FROM crspm.msf_v2
    WHERE mthcaldt >= '{start}'
"""


def _configured_username():
    """WRDS username from the project configuration, or "" (the wrds package then
    uses ~/.pgpass or prompts). Never raises, so code that does not connect
    (tests, CI) does not need credentials."""
    try:
        return config("WRDS_USERNAME")
    except ValueError:
        return ""


def _query(sql, date_columns, wrds_username):
    import wrds

    username = wrds_username or _configured_username()
    db = wrds.Connection(wrds_username=username)
    try:
        return db.raw_sql(sql, date_cols=date_columns)
    finally:
        db.close()


def pull_CRSP_listing_dates(wrds_username=None):
    """First and last month each permno appears in the CRSP monthly file."""
    return _query(LISTING_QUERY, ["first_month", "last_month"], wrds_username)


def pull_CRSP_monthly_shares(start="1959-01-01", wrds_username=None):
    """Monthly shares outstanding (thousands) and the cumulative share factor."""
    frame = _query(SHARES_QUERY.format(start=start), ["month"], wrds_username)
    frame["month"] = frame["month"] + pd.offsets.MonthEnd(0)
    return frame


def split_adjusted_shares(shares):
    """Shares outstanding in a common unit across splits: ``shrout * cfacshr``.

    ``shares`` has ``shrout`` (thousands) and ``cfacshr``; the result is in
    shares. A change in this series reflects issuance and repurchases, not
    splits or stock dividends.
    """
    return shares["shrout"] * 1000.0 * shares["cfacshr"]


def age_in_months(first_month, month):
    """Number of months from a stock's first CRSP month to ``month`` (>= 0)."""
    first = pd.to_datetime(first_month)
    current = pd.to_datetime(month)
    return (current.year - first.year) * 12 + (current.month - first.month)


def load_CRSP_listing_dates(data_dir=DATA_DIR):
    """Load the cached listing dates."""
    return pd.read_parquet(Path(data_dir) / CRSP_LISTING_FILE)


def load_CRSP_monthly_shares(data_dir=DATA_DIR):
    """Load the cached monthly shares and factors."""
    return pd.read_parquet(Path(data_dir) / CRSP_MONTHLY_SHARES_FILE)


if __name__ == "__main__":
    pull_CRSP_listing_dates().to_parquet(DATA_DIR / CRSP_LISTING_FILE)
    pull_CRSP_monthly_shares().to_parquet(DATA_DIR / CRSP_MONTHLY_SHARES_FILE)
