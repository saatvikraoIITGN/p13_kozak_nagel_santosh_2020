"""The returns-table format: the interface between data building and estimation.

Every set of portfolio returns in this project, whether the authors' posted
portfolios (REFERENCE tier) or portfolios we build from CRSP and Compustat
(OWN_BUILD tier), is stored and passed around as one *returns table*. The
estimator, the validation checks, and the report all consume this format, so
the data side and the methods side can be built in parallel.

Schema
------
- Index: ``date``, a sorted, unique ``DatetimeIndex`` (daily trading days).
- Returns are **decimal** (0.01 means 1%), simple (not log) returns per period.
- ``rme``: market excess return (CRSP value-weighted return minus the
  risk-free rate). Required. This is the authors' column name.
- ``mkt`` (CRSP value-weighted total return) and ``rf`` (risk-free rate):
  optional but present in own-build tables; if both are present then
  ``rme == mkt - rf`` is enforced.
- One column per portfolio, named ``r_<name>`` (see the naming helpers below).
  Missing returns are NaN; the estimators use complete cases (see
  :func:`complete_cases`), as the authors' code does.

Naming conventions
------------------
- Anomaly portfolio: ``r_<anomaly>``, lower-case, using the authors' short
  names (``r_value``, ``r_mom12``, ``r_indrrevlv``).
- Square (power) portfolio: ``r_<anomaly>_sq``; cube: ``r_<anomaly>_cu``.
- Interaction portfolio: ``r_<a>_x_<b>`` with ``a`` and ``b`` in alphabetical
  order, so each pair has exactly one name.
- Anomaly names contain only letters and digits (no underscores), which keeps
  the three forms unambiguous.

Files (parquet)
---------------
``returns_<set>_<tier>_<freq>.parquet`` in ``DATA_DIR``, where ``set`` is one of
``anom50``, ``anom50inter`` (the 1,375 interaction and power portfolios),
``wfr80``, ``wfr80inter``; ``tier`` is ``ref`` (authors' data) or ``own`` (our
build); and ``freq`` is ``daily``. Example: ``returns_anom50_own_daily.parquet``.
"""

import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from settings import config

MARKET_COLUMN = "rme"
MKT_COLUMN = "mkt"
RF_COLUMN = "rf"
PORTFOLIO_PREFIX = "r_"
SQUARE_SUFFIX = "_sq"
CUBE_SUFFIX = "_cu"
INTERACTION_SEPARATOR = "_x_"

PORTFOLIO_SETS = ("anom50", "anom50inter", "wfr80", "wfr80inter")
TIERS = ("ref", "own")
FREQUENCIES = ("daily",)

# A single return beyond this raises a WARNING (it can be a legitimate extreme move in a
# concentrated portfolio, so it is not an error).
MAX_PLAUSIBLE_ABS_RETURN = 1.0
# Daily market and portfolio returns have a standard deviation around 0.01. If the market's,
# or the median portfolio's, is above this the table is almost certainly in percent (error).
MAX_PLAUSIBLE_MARKET_STD = 0.1
RME_TOLERANCE = 1e-8

_ANOMALY_NAME = re.compile(r"^[a-z0-9]+$")


# --------------------------------------------------------------------------
# Naming
# --------------------------------------------------------------------------
def _check_anomaly_name(name):
    if not _ANOMALY_NAME.match(name):
        raise ValueError(
            f"Anomaly name {name!r} must be lower-case letters and digits only."
        )


def portfolio_name(anomaly):
    """Column name for an anomaly portfolio, e.g. ``'value'`` -> ``'r_value'``."""
    _check_anomaly_name(anomaly)
    return f"{PORTFOLIO_PREFIX}{anomaly}"


def square_name(anomaly):
    """Column name for the square of an anomaly characteristic's portfolio."""
    return portfolio_name(anomaly) + SQUARE_SUFFIX


def cube_name(anomaly):
    """Column name for the cube of an anomaly characteristic's portfolio."""
    return portfolio_name(anomaly) + CUBE_SUFFIX


def interaction_name(anomaly_a, anomaly_b):
    """Column name for an interaction portfolio (names sorted alphabetically)."""
    if anomaly_a == anomaly_b:
        raise ValueError("An interaction needs two different anomalies; use square_name.")
    first, second = sorted([anomaly_a, anomaly_b])
    _check_anomaly_name(first)
    _check_anomaly_name(second)
    return f"{PORTFOLIO_PREFIX}{first}{INTERACTION_SEPARATOR}{second}"


def parse_portfolio_name(column):
    """Split a portfolio column into ``(kind, anomalies)``.

    ``kind`` is ``'anomaly'``, ``'square'``, ``'cube'`` or ``'interaction'``; ``anomalies``
    is a tuple of one or two anomaly names.
    """
    if not column.startswith(PORTFOLIO_PREFIX):
        raise ValueError(f"{column!r} does not start with {PORTFOLIO_PREFIX!r}.")
    body = column[len(PORTFOLIO_PREFIX) :]
    if INTERACTION_SEPARATOR in body:
        first, second = body.split(INTERACTION_SEPARATOR)
        kind, anomalies = "interaction", (first, second)
        if first > second:
            raise ValueError(f"{column!r}: interaction names must be in alphabetical order.")
    elif body.endswith(SQUARE_SUFFIX):
        kind, anomalies = "square", (body[: -len(SQUARE_SUFFIX)],)
    elif body.endswith(CUBE_SUFFIX):
        kind, anomalies = "cube", (body[: -len(CUBE_SUFFIX)],)
    else:
        kind, anomalies = "anomaly", (body,)
    for anomaly in anomalies:
        _check_anomaly_name(anomaly)
    return kind, anomalies


def returns_table_path(portfolio_set, tier, freq="daily", data_dir=None):
    """Path of the parquet file for a returns table, following the convention."""
    if portfolio_set not in PORTFOLIO_SETS:
        raise ValueError(f"portfolio_set must be one of {PORTFOLIO_SETS}.")
    if tier not in TIERS:
        raise ValueError(f"tier must be one of {TIERS}.")
    if freq not in FREQUENCIES:
        raise ValueError(f"freq must be one of {FREQUENCIES}.")
    data_dir = Path(data_dir if data_dir is not None else config("DATA_DIR"))
    return data_dir / f"returns_{portfolio_set}_{tier}_{freq}.parquet"


# --------------------------------------------------------------------------
# Access and validation
# --------------------------------------------------------------------------
def portfolio_columns(table):
    """Return the portfolio (``r_*``) columns of a returns table, in order."""
    return [c for c in table.columns if c.startswith(PORTFOLIO_PREFIX)]


def validate_returns_table(table):
    """Raise ValueError unless ``table`` follows the returns-table schema.

    Returns the table unchanged so the call can be chained.
    """
    if not isinstance(table.index, pd.DatetimeIndex):
        raise ValueError("Index must be a DatetimeIndex of dates.")
    if table.index.name != "date":
        raise ValueError("Index must be named 'date'.")
    if not table.index.is_monotonic_increasing:
        raise ValueError("Dates must be sorted ascending.")
    if table.index.has_duplicates:
        raise ValueError("Dates must be unique.")
    if MARKET_COLUMN not in table.columns:
        raise ValueError(f"Missing required market column {MARKET_COLUMN!r}.")
    others = [c for c in table.columns if c not in (MARKET_COLUMN, MKT_COLUMN, RF_COLUMN)]
    bad = [c for c in others if not c.startswith(PORTFOLIO_PREFIX)]
    if bad:
        raise ValueError(f"Unexpected columns (portfolios must start with 'r_'): {bad[:5]}")
    ports = portfolio_columns(table)
    if not ports:
        raise ValueError("No portfolio columns (r_*) found.")
    if len(set(table.columns)) != len(table.columns):
        raise ValueError("Column names must be unique.")
    for column in ports:
        parse_portfolio_name(column)

    value_columns = [MARKET_COLUMN] + [c for c in (MKT_COLUMN, RF_COLUMN) if c in table.columns] + ports
    values = table[value_columns]
    if not all(pd.api.types.is_float_dtype(values[c]) for c in value_columns):
        raise ValueError("All return columns must have float dtype.")
    if np.isinf(values.to_numpy()).any():
        raise ValueError("Returns must be finite or NaN (no infinities).")
    if table[ports].isna().all().any():
        empty = table[ports].columns[table[ports].isna().all()].tolist()
        raise ValueError(f"Portfolio columns with no data: {empty[:5]}")
    if table[MARKET_COLUMN].std() > MAX_PLAUSIBLE_MARKET_STD:
        raise ValueError("Market returns look like percent; use decimal returns.")
    if table[ports].std().median() > MAX_PLAUSIBLE_MARKET_STD:
        raise ValueError("Portfolio returns look like percent; use decimal returns.")
    if values.abs().max().max() > MAX_PLAUSIBLE_ABS_RETURN:
        # A single return above 100% can be legitimate (a concentrated long-short portfolio on an
        # extreme day), so this only warns; the scale checks above catch unit errors.
        warnings.warn(
            "A return exceeds 100%; check that returns are decimal (0.01 = 1%), not percent.",
            stacklevel=2,
        )
    if MKT_COLUMN in table.columns and RF_COLUMN in table.columns:
        gap = (table[MARKET_COLUMN] - (table[MKT_COLUMN] - table[RF_COLUMN])).abs().max()
        if gap > RME_TOLERANCE:
            raise ValueError("rme must equal mkt - rf where both are present.")
    return table


def complete_cases(table, include_market=False):
    """Drop dates on which any portfolio return is missing (the authors' rule).

    The authors' loader keeps dates with a missing market return (its filter ignores
    ``rme``), so that is the default. Estimation needs a market return on every date:
    pass ``include_market=True`` to drop those dates as well.
    """
    columns = portfolio_columns(table) + ([MARKET_COLUMN] if include_market else [])
    return table.loc[table[columns].notna().all(axis=1)]


def from_date_column(frame):
    """Convert a frame with a ``date`` column (e.g. the reference loader's output).

    Returns a validated returns table indexed by ``date``.
    """
    table = frame.set_index("date").sort_index()
    table.index = pd.DatetimeIndex(table.index, name="date")
    return validate_returns_table(table)


def save_returns_table(table, path):
    """Validate a returns table and write it to parquet at ``path``."""
    validate_returns_table(table)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path)
    return path


def load_returns_table(path):
    """Read a returns-table parquet file and validate it."""
    return validate_returns_table(pd.read_parquet(path))
