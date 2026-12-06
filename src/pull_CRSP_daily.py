"""Pull the CRSP daily stock file and daily market index from WRDS.

The daily stock file (CIZ format, ``crsp.dsf_v2``) has about 110 million rows,
so it is pulled one calendar year at a time and stored as one parquet file per
year under ``_data/CRSP_daily/``. Years that already exist on disk are skipped,
except the most recent year, which is always refreshed.

Universe (applied in the WRDS query to keep the download small): U.S.-listed
common stock (``securitytype = 'EQTY'`` and ``securitysubtype = 'COM'``) whose
primary exchange is NYSE, AMEX, or NASDAQ. Further filters (the paper's
0.01%-of-aggregate-market-cap rule, penny stocks, and so on) are applied later
in the cleaning code, not here, so the raw pull stays reusable.

The daily value-weighted index (``crsp.dsi``: ``vwretd``, ``ewretd``, ...) is
pulled alongside it and is the reconciliation target for data validation
(README, "Data validation").

Run as a script (``python src/pull_CRSP_daily.py``) to pull everything between
START_DATE and END_DATE from ``settings.py``. Needs WRDS access; see README.
"""

import json
from pathlib import Path

import pandas as pd

from settings import config
from wrds_outputs import (
    CRSP_DAILY_DIR_NAME,
    CRSP_DAILY_MANIFEST_FILE,
    CRSP_DSI_FILE,
)

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

# The paper's daily samples start in November 1973 (settings.PAPER_ANOMALY_START)
# and portfolios are formed from monthly characteristics, so the daily file is
# only needed from one year earlier (a year of lag history). Starting here
# instead of START_DATE (1960) cuts the download from about 3 GB to about 2 GB.
DAILY_PULL_START = pd.Timestamp("1972-01-01")

# Raw CIZ column -> name used downstream (same renames as the monthly pull).
DAILY_COLUMN_RENAMES = {
    "dlycaldt": "date",
    "dlyret": "ret",
    "dlyretx": "retx",
    "dlyprc": "prc",
    "dlyvol": "vol",
    "dlycap": "market_cap",
}


def years_between(start_date, end_date):
    """Return the calendar years from start_date through end_date, inclusive."""
    return list(range(pd.Timestamp(start_date).year, pd.Timestamp(end_date).year + 1))


def daily_year_path(year, data_dir=DATA_DIR):
    """Return the parquet path for one year of the daily stock file."""
    return Path(data_dir) / CRSP_DAILY_DIR_NAME / f"CRSP_daily_{year}.parquet"


def build_daily_query(year):
    """Return the SQL for one calendar year of the filtered CIZ daily file."""
    return f"""
    SELECT
        permno,
        dlycaldt,
        dlyret,
        dlyretx,
        dlyprc,
        dlyvol,
        dlycap,
        shrout,
        primaryexch,
        siccd
    FROM crsp.dsf_v2
    WHERE dlycaldt BETWEEN '{year}-01-01' AND '{year}-12-31'
        AND securitytype = 'EQTY'
        AND securitysubtype = 'COM'
        AND primaryexch IN ('N', 'A', 'Q')
    """


def _connect(wrds_username=None):
    """Open a WRDS connection (imports wrds lazily so tests need no WRDS)."""
    import wrds

    username = wrds_username or config("WRDS_USERNAME", default="")
    return wrds.Connection(wrds_username=username)


def pull_CRSP_daily_year(year, wrds_username=None, db=None):
    """Pull one calendar year of daily stock data and return it as a DataFrame."""
    own_connection = db is None
    if own_connection:
        db = _connect(wrds_username)
    df = db.raw_sql(build_daily_query(year), date_cols=["dlycaldt"])
    if own_connection:
        db.close()
    df = df.rename(columns=DAILY_COLUMN_RENAMES)
    df["shrout"] = df["shrout"] * 1000  # CRSP reports thousands of shares
    df["market_cap"] = df["market_cap"] * 1000  # CRSP reports $ thousands
    return df


def pull_CRSP_daily(
    start_date=max(pd.Timestamp(START_DATE), DAILY_PULL_START),
    end_date=END_DATE,
    data_dir=DATA_DIR,
    wrds_username=None,
):
    """Pull every missing year of the daily stock file and write the manifest.

    Existing year files are kept (the raw pull is expensive); only the most
    recent year is re-pulled because it may still be incomplete. A year for
    which WRDS returns no rows (e.g. past the end of the CRSP subscription) is
    skipped and left out of the manifest. Returns the years now on disk.
    """
    years = years_between(start_date, end_date)
    (Path(data_dir) / CRSP_DAILY_DIR_NAME).mkdir(parents=True, exist_ok=True)
    db = _connect(wrds_username)
    try:
        for year in years:
            path = daily_year_path(year, data_dir)
            if path.exists() and year != years[-1]:
                continue
            print(f"Pulling CRSP daily {year}...", flush=True)
            df = pull_CRSP_daily_year(year, db=db)
            if df.empty:
                print(f"  no rows for {year}; skipping.", flush=True)
                path.unlink(missing_ok=True)
                continue
            df.to_parquet(path)
    finally:
        db.close()
    years = [year for year in years if daily_year_path(year, data_dir).exists()]
    manifest = {"years": years, "start_date": str(start_date), "end_date": str(end_date)}
    (Path(data_dir) / CRSP_DAILY_MANIFEST_FILE).write_text(json.dumps(manifest))
    return years


def pull_CRSP_daily_index(
    start_date=max(pd.Timestamp(START_DATE), DAILY_PULL_START),
    end_date=END_DATE,
    wrds_username=None,
):
    """Pull the CRSP daily market index (vwretd, ewretd, ...) from crsp.dsi."""
    query = f"""
        SELECT *
        FROM crsp.dsi
        WHERE date BETWEEN '{pd.Timestamp(start_date):%Y-%m-%d}'
            AND '{pd.Timestamp(end_date):%Y-%m-%d}'
    """
    db = _connect(wrds_username)
    df = db.raw_sql(query, date_cols=["date"])
    db.close()
    return df


def load_CRSP_daily(years=None, data_dir=DATA_DIR, columns=None):
    """Load cached daily stock data for the given years (default: all years)."""
    manifest_path = Path(data_dir) / CRSP_DAILY_MANIFEST_FILE
    if years is None:
        years = json.loads(manifest_path.read_text())["years"]
    frames = [
        pd.read_parquet(daily_year_path(year, data_dir), columns=columns)
        for year in years
    ]
    return pd.concat(frames, ignore_index=True)


def load_CRSP_daily_index(data_dir=DATA_DIR):
    """Load the cached CRSP daily index parquet."""
    return pd.read_parquet(Path(data_dir) / CRSP_DSI_FILE)


if __name__ == "__main__":
    pull_CRSP_daily()
    pull_CRSP_daily_index().to_parquet(DATA_DIR / CRSP_DSI_FILE)
