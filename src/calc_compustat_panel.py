"""Clean Compustat annual data and align it to portfolio formation months.

Data cleaning only (no characteristic formulas; see
``calc_compustat_characteristics.py``). Steps:

1. **Annual panel.** One row per firm and calendar year of the fiscal year-end;
   if a firm has two fiscal year-ends in a calendar year the later one is kept.
   Book equity follows Fama and French: stockholders' equity (``seq``, or
   ``ceq + pstk`` if missing) plus deferred taxes and investment tax credit
   minus preferred stock (redemption, then liquidating, then par value),
   and is missing unless positive.
2. **CRSP link.** Compustat ``gvkey`` is mapped to CRSP ``permno`` with the
   CCM link table (link types LC and LU, primary links preferred), valid on the
   fiscal year-end date.
3. **Lags.** Prior-year values (``_l1``, and ``at_l2``) are taken from the same
   firm's consecutive fiscal years; they are missing if the earlier year is.
4. **Alignment.** The authors' timing rule (https://serhiykozak.com/data/anom_doc.pdf):
   returns from July of year ``Y`` to June of year ``Y+1`` use the fiscal year
   ending in calendar year ``Y-1``; returns from January to June of year ``Y``
   use the fiscal year ending in ``Y-2``. A characteristic computed at a
   formation month end applies to the *next* month's returns.
"""

import numpy as np
import pandas as pd

LINK_TYPES = ("LC", "LU")
LAG_COLUMNS = [
    "at", "act", "che", "lct", "dlc", "dltt", "txp", "dp", "ppegt", "ppent", "invt", "capx",
    "sale", "cogs", "rect", "aco", "intan", "ao", "ap", "lco", "lo", "ib", "gp", "revt",
]
DOLLARS_PER_MILLION = 1e6  # Compustat reports in $ millions; CRSP market cap is in dollars


def book_equity(frame):
    """Fama-French book equity; missing unless strictly positive."""
    preferred = frame["pstkrv"].fillna(frame["pstkl"]).fillna(frame["pstk"]).fillna(0.0)
    equity = frame["seq"].fillna(frame["ceq"] + frame["pstk"].fillna(0.0))
    be = equity + frame["txditc"].fillna(0.0) - preferred
    return be.where(be > 0)


def to_float64(frame):
    """Convert pandas nullable numeric columns (``Float64``, ``Int64``) to plain ``float64``.

    The WRDS pull stores Compustat items as nullable types, where a comparison with
    a missing value is itself missing (``NA > 0`` is ``NA``). Characteristic code is
    written, and tested, for ordinary floats, where ``NaN > 0`` is simply False, so
    the data is normalized here at the cleaning boundary. Keys and dates are untouched.
    """
    frame = frame.copy()
    for column in frame.columns:
        if isinstance(frame[column].dtype, (pd.Float64Dtype, pd.Int64Dtype, pd.Float32Dtype, pd.Int32Dtype)):
            frame[column] = frame[column].to_numpy(dtype="float64", na_value=np.nan)
    return frame


def annual_panel(comp):
    """One row per (gvkey, calendar year of datadate), with book equity added.

    Numeric columns are converted to plain ``float64`` (see :func:`to_float64`).
    """
    comp = to_float64(comp.sort_values(["gvkey", "datadate"]))
    comp["cal_year"] = comp["datadate"].dt.year
    comp = comp.drop_duplicates(["gvkey", "cal_year"], keep="last")
    comp["be"] = book_equity(comp)
    return comp.reset_index(drop=True)


def link_to_permno(annual, ccm):
    """Attach ``permno`` using valid CCM links on each fiscal year-end date.

    Among several valid links, primary (``P``) beats ``C`` and ``LC`` beats ``LU``.
    Firms with no valid link are dropped, and each (permno, calendar year) keeps one row.
    """
    links = ccm[ccm["linktype"].isin(LINK_TYPES)].copy()
    links["linkenddt"] = links["linkenddt"].fillna(pd.Timestamp("2262-01-01"))
    links["rank"] = links["linkprim"].map({"P": 0, "C": 1}).fillna(2) * 10 + links["linktype"].map(
        {"LC": 0, "LU": 1}
    ).fillna(2)
    merged = annual.merge(links[["gvkey", "permno", "linkdt", "linkenddt", "rank"]], on="gvkey")
    merged = merged[(merged["datadate"] >= merged["linkdt"]) & (merged["datadate"] <= merged["linkenddt"])]
    merged = merged.sort_values(["gvkey", "datadate", "rank"]).drop_duplicates(["gvkey", "datadate"])
    # One row per stock-year: two firms can link to the same permno in a year (for example
    # around a merger); keep the better link, then the later fiscal year-end.
    merged = merged.sort_values(["permno", "cal_year", "rank", "datadate"], ascending=[True, True, True, False])
    merged = merged.drop_duplicates(["permno", "cal_year"])
    merged["permno"] = merged["permno"].astype(int)
    return merged.drop(columns=["linkdt", "linkenddt", "rank"]).reset_index(drop=True)


def add_lags(annual, columns=None):
    """Add ``<col>_l1`` (previous fiscal year) for ``columns`` and ``at_l2``.

    A lag is missing when the firm has no row for the previous calendar year.
    """
    columns = [c for c in (columns or LAG_COLUMNS) if c in annual.columns]
    base = annual[["gvkey", "cal_year"] + columns]
    previous = base.assign(cal_year=base["cal_year"] + 1).rename(columns={c: f"{c}_l1" for c in columns})
    out = annual.merge(previous, on=["gvkey", "cal_year"], how="left")
    two_back = base[["gvkey", "cal_year", "at"]].assign(cal_year=base["cal_year"] + 2).rename(columns={"at": "at_l2"})
    return out.merge(two_back, on=["gvkey", "cal_year"], how="left")


def fiscal_year_for_formation(formation_dates):
    """Calendar year of the fiscal year-end used at each formation month end.

    The return month is the month after the formation month: July-December
    return months use ``Y-1``, January-June ones use ``Y-2``.
    """
    return_month = pd.DatetimeIndex(formation_dates) + pd.offsets.MonthEnd(1)
    return np.where(return_month.month >= 7, return_month.year - 1, return_month.year - 2)


def december_market_equity(me_wide):
    """December market equity in $ millions, indexed (permno, cal_year).

    ``me_wide`` is a month x permno frame of month-end market cap in dollars.
    Compustat is in millions of dollars, so the result is divided by 1e6 to put
    ratios such as book-to-market in consistent units.
    """
    december = me_wide[me_wide.index.month == 12]
    long = december.rename_axis("month").reset_index().melt(
        id_vars="month", var_name="permno", value_name="me_dec"
    )
    long["cal_year"] = long["month"].dt.year
    long["me_dec"] = long["me_dec"] / DOLLARS_PER_MILLION
    return long.dropna(subset=["me_dec"]).set_index(["permno", "cal_year"])["me_dec"]


def align_to_formation(index, annual, me_dec):
    """Accounting data (with lags and December market equity) at each (date, permno).

    ``index`` is a MultiIndex (formation date, permno); ``annual`` is the output of
    :func:`add_lags`; ``me_dec`` is from :func:`december_market_equity`.
    Returns a frame on ``index``.
    """
    keys = index.to_frame(index=False)
    keys["cal_year"] = fiscal_year_for_formation(keys["date"])
    me = me_dec.rename("me_dec").reset_index()
    data = annual.drop(columns=["gvkey", "datadate"], errors="ignore")
    merged = keys.merge(data, on=["permno", "cal_year"], how="left").merge(
        me, on=["permno", "cal_year"], how="left"
    )
    if len(merged) != len(keys):
        raise ValueError(
            f"Alignment changed the number of rows ({len(keys)} -> {len(merged)}): "
            "the accounting data has duplicate (permno, cal_year) rows."
        )
    merged.index = index
    return merged.drop(columns=["date", "permno"])
