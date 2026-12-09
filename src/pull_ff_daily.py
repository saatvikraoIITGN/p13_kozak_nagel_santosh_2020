"""Pull the daily Fama-French factors from WRDS (``ff.factors_daily``).

``mktrf`` is the market excess return, ``rf`` the risk-free rate, and ``smb``,
``hml``, ``umd`` the other factors, all in decimal daily returns. They give the
market return (``rme``) and risk-free rate of the own-build returns tables, and
the three factors for idiosyncratic volatility. The table runs well past the
end of the CRSP legacy index (which stops in 2024), so it covers the full sample.
"""

from pathlib import Path

import pandas as pd

from settings import config
from wrds_outputs import FF5_DAILY_FILE, FF_DAILY_FILE

DATA_DIR = Path(config("DATA_DIR"))
FF_DAILY_COLUMNS = ["date", "mktrf", "smb", "hml", "rf", "umd"]
FF5_DAILY_COLUMNS = ["date", "mktrf", "smb", "hml", "rmw", "cma", "rf", "umd"]


def build_query(first_date="1960-01-01"):
    """SQL for the daily factors from ``first_date``."""
    return f"""
        SELECT {", ".join(FF_DAILY_COLUMNS)}
        FROM ff.factors_daily
        WHERE date >= '{first_date}'
        ORDER BY date
    """


def build_ff5_query(first_date="1963-07-01"):
    """SQL for the daily five factors plus momentum (``ff.fivefactors_daily``)."""
    return f"""
        SELECT {", ".join(FF5_DAILY_COLUMNS)}
        FROM ff.fivefactors_daily
        WHERE date >= '{first_date}'
        ORDER BY date
    """


def _configured_username():
    """WRDS username from the project configuration, or "" (wrds then uses ~/.pgpass)."""
    try:
        return config("WRDS_USERNAME")
    except ValueError:
        return ""


def pull_ff_daily(first_date=None, wrds_username=None):
    """Pull the daily factors from WRDS; ``first_date`` defaults to ``START_DATE``."""
    import wrds

    first = pd.Timestamp(first_date if first_date is not None else config("START_DATE"))
    db = wrds.Connection(wrds_username=wrds_username or _configured_username())
    try:
        frame = db.raw_sql(build_query(f"{first:%Y-%m-%d}"), date_cols=["date"])
    finally:
        db.close()
    frame[FF_DAILY_COLUMNS[1:]] = frame[FF_DAILY_COLUMNS[1:]].astype("float64")
    return frame


def pull_ff5_daily(first_date="1963-07-01", wrds_username=None):
    """Pull the daily five factors plus momentum (decimal returns) from WRDS."""
    import wrds

    db = wrds.Connection(wrds_username=wrds_username or _configured_username())
    try:
        frame = db.raw_sql(build_ff5_query(first_date), date_cols=["date"])
    finally:
        db.close()
    frame[FF5_DAILY_COLUMNS[1:]] = frame[FF5_DAILY_COLUMNS[1:]].astype("float64")
    return frame


def load_ff5_daily(data_dir=DATA_DIR):
    """Load the cached daily five factors plus momentum, indexed by date."""
    return pd.read_parquet(Path(data_dir) / FF5_DAILY_FILE).set_index("date").sort_index()


def load_ff_daily(data_dir=DATA_DIR):
    """Load the cached daily factors, indexed by date."""
    return pd.read_parquet(Path(data_dir) / FF_DAILY_FILE).set_index("date").sort_index()


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    pull_ff_daily().to_parquet(DATA_DIR / FF_DAILY_FILE)
    pull_ff5_daily().to_parquet(DATA_DIR / FF5_DAILY_FILE)
