"""Pull the Compustat annual and quarterly variables the 50 anomalies need.

The authors' definitions (https://serhiykozak.com/data/anom_doc.pdf) use many
more Compustat items than the Fama-French pull in ``pull_CRSP_Compustat.py``.
This module pulls them, unmodified, from ``comp.funda`` (annual) and
``comp.fundq`` (quarterly). It only pulls: lags, merges with CRSP, and the
characteristic formulas live in the cleaning and characteristic modules.

Standard Compustat filters: industrial format, standardized records, domestic
population, consolidated statements. Both pulls start in 1959 so that
characteristics needing a year or more of history are available at the start
of the paper's sample (November 1973).

Variable guide (Compustat item names):

- balance sheet: at, act, che, lct, dlc, dltt, txp, mib, pstk, ceq, seq,
  txditc, pstkrv, pstkl, ppegt, ppent, invt, rect, aco, intan, ao, ap, lco, lo
- income statement: sale, revt, cogs, gp, xsga, xint, ebit, ib, ni, dp
- cash flow and payout: capx, dltis, prstkc, sstk, dvt, dvc, oancf
- other: sich (historical SIC), fyear, datadate
- quarterly: ibq, epspxq (EPS excluding extraordinary items, for SUE), atq, ceqq, seqq, txditcq, pstkq, pstkrq, saleq, rdq (report
  date, for the one-month reporting lag), fyearq, fqtr
"""

from pathlib import Path

import pandas as pd

from settings import config
from wrds_outputs import COMPUSTAT_ANNUAL_ANOMALY_FILE, COMPUSTAT_QUARTERLY_ANOMALY_FILE

DATA_DIR = Path(config("DATA_DIR"))
FIRST_DATADATE = "1959-01-01"

ANNUAL_COLUMNS = [
    "gvkey", "datadate", "fyear",
    "at", "act", "che", "lct", "dlc", "dltt", "txp", "mib", "pstk", "ceq", "seq",
    "txditc", "pstkrv", "pstkl", "ppegt", "ppent", "invt", "rect", "aco", "intan",
    "ao", "ap", "lco", "lo",
    "sale", "revt", "cogs", "gp", "xsga", "xint", "ebit", "ib", "ni", "dp",
    "capx", "dltis", "prstkc", "sstk", "dvt", "dvc", "oancf",
    "sich",
]

QUARTERLY_COLUMNS = [
    "gvkey", "datadate", "rdq", "fyearq", "fqtr",
    "ibq", "epspxq", "atq", "ceqq", "seqq", "txditcq", "pstkq", "pstkrq", "saleq",
]

STANDARD_FILTER = """
    indfmt = 'INDL'   -- industrial companies
    AND datafmt = 'STD'  -- standardized records
    AND popsrc = 'D'     -- domestic population
    AND consol = 'C'     -- consolidated statements
"""


def build_query(table, columns, first_datadate=FIRST_DATADATE):
    """SQL for one Compustat table with the standard filters from ``first_datadate``."""
    select = ", ".join(columns)
    return f"""
        SELECT {select}
        FROM comp.{table}
        WHERE {STANDARD_FILTER}
            AND datadate >= '{first_datadate}'
    """


def _configured_username():
    """WRDS username from the project configuration, or "" (the wrds package then
    uses ~/.pgpass or prompts). Never raises, so code that does not connect
    (tests, CI) does not need credentials."""
    try:
        return config("WRDS_USERNAME")
    except ValueError:
        return ""


def _pull(table, columns, date_columns, wrds_username):
    import wrds

    username = wrds_username or _configured_username()
    db = wrds.Connection(wrds_username=username)
    try:
        return db.raw_sql(build_query(table, columns), date_cols=date_columns)
    finally:
        db.close()


def pull_compustat_annual(wrds_username=None):
    """Pull the annual anomaly variables (``comp.funda``)."""
    return _pull("funda", ANNUAL_COLUMNS, ["datadate"], wrds_username)


def pull_compustat_quarterly(wrds_username=None):
    """Pull the quarterly anomaly variables (``comp.fundq``), with the report date ``rdq``."""
    return _pull("fundq", QUARTERLY_COLUMNS, ["datadate", "rdq"], wrds_username)


def load_compustat_annual(data_dir=DATA_DIR):
    """Load the cached annual anomaly variables."""
    return pd.read_parquet(Path(data_dir) / COMPUSTAT_ANNUAL_ANOMALY_FILE)


def load_compustat_quarterly(data_dir=DATA_DIR):
    """Load the cached quarterly anomaly variables."""
    return pd.read_parquet(Path(data_dir) / COMPUSTAT_QUARTERLY_ANOMALY_FILE)


if __name__ == "__main__":
    pull_compustat_annual().to_parquet(DATA_DIR / COMPUSTAT_ANNUAL_ANOMALY_FILE)
    pull_compustat_quarterly().to_parquet(DATA_DIR / COMPUSTAT_QUARTERLY_ANOMALY_FILE)
