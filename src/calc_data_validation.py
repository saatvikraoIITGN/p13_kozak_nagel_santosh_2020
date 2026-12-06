"""Data validation: check the CRSP data itself against independent sources.

Unit tests check code against inputs we built; the checks here compare data
with independent sources or known identities. Thresholds come from
``validation_tolerances.py`` and were fixed before any result was computed.

Checks (README, "Data validation"):

1. Market return built from the CRSP daily stock file versus the published
   CRSP value-weighted index (``crsp.dsi.vwretd``), compared monthly.
2. Trading-day coverage: every trading day in the independent index appears in
   the stock file, in particular all 22 days of March 2020.
3. The paper's size filter (drop stocks below 0.01% of aggregate market cap)
   removes a stable share of stocks each month; a sample-attrition table and
   the number of eligible stocks over time are produced for the report.
4. Long-short portfolio weights net to zero, and portfolio returns track the
   authors' posted portfolios (functions are generic; they run on the
   own-build portfolios once those exist).

The daily file is processed one year at a time (carrying the previous year's
last market caps across the boundary) so memory stays small.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from pull_CRSP_daily import load_CRSP_daily, load_CRSP_daily_index
from settings import config
from validation_tolerances import VALIDATION

PAPER_SAMPLE_START = pd.Timestamp(config("PAPER_ANOMALY_START"))

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

# The paper excludes stocks whose market cap is below 0.01% of the aggregate
# market capitalization (Internet Appendix D / Section 3; see README).
SIZE_FILTER_SHARE = 0.0001


def add_lagged_market_cap(df, carry=None):
    """Add ``lag_cap``, each stock's market cap on its previous trading day.

    ``df`` needs ``permno``, ``date`` and ``market_cap``. ``carry`` is an
    optional frame with the previous chunk's last row per stock, so the first
    day of a year is lagged correctly across the year boundary.
    """
    df = df.sort_values(["permno", "date"]).copy()
    parts = [df[["permno", "date", "market_cap"]].assign(in_chunk=True)]
    if carry is not None and len(carry):
        parts.insert(0, carry[["permno", "date", "market_cap"]].assign(in_chunk=False))
    combined = pd.concat(parts).sort_values(["permno", "date"])
    combined["lag_cap"] = combined.groupby("permno")["market_cap"].shift(1)
    df["lag_cap"] = combined.loc[combined["in_chunk"], "lag_cap"].to_numpy()
    return df


def calc_value_weighted_daily(df):
    """Daily value-weighted return, weighting by previous-day market cap.

    Stocks need a non-missing return and previous-day market cap. Returns a
    DataFrame indexed by date with ``vw_ret`` and ``n_stocks``.
    """
    valid = df.dropna(subset=["ret", "lag_cap"])
    valid = valid.loc[valid["lag_cap"] > 0]
    weighted = (valid["ret"] * valid["lag_cap"]).groupby(valid["date"]).sum()
    total = valid["lag_cap"].groupby(valid["date"]).sum()
    out = pd.DataFrame({"vw_ret": weighted / total})
    out["n_stocks"] = valid.groupby("date")["permno"].count()
    return out


def compound_to_monthly(daily_returns):
    """Compound a daily return Series (DatetimeIndex) into month-end returns."""
    return (1 + daily_returns).groupby(daily_returns.index.to_period("M")).prod() - 1


def apply_size_filter(df, share=SIZE_FILTER_SHARE):
    """Flag stocks at or above ``share`` of that day's aggregate market cap.

    Uses the previous day's market cap (``lag_cap``), which is what is known
    when the day's return is earned. Adds ``eligible`` (bool).
    """
    df = df.copy()
    aggregate = df.groupby("date")["lag_cap"].transform("sum")
    df["eligible"] = df["lag_cap"] >= share * aggregate
    return df


def summarize_year(df, carry=None):
    """Return per-year validation inputs: daily VW return and filter counts."""
    df = add_lagged_market_cap(df, carry)
    daily = calc_value_weighted_daily(df)
    flagged = apply_size_filter(df.dropna(subset=["lag_cap"]))
    counts = flagged.groupby("date").agg(
        stocks_with_lag_cap=("permno", "count"),
        eligible=("eligible", "sum"),
    )
    n_ret = df.dropna(subset=["ret"]).groupby("date")["permno"].count()
    counts["stocks_raw"] = df.groupby("date")["permno"].count()
    counts["stocks_with_return"] = n_ret
    return daily, counts, df


def run_daily_validation(years, data_dir=DATA_DIR):
    """Process each year; return (daily VW returns, daily filter counts)."""
    dailies, countses = [], []
    carry = None
    for year in years:
        df = load_CRSP_daily(
            years=[year],
            data_dir=data_dir,
            columns=["permno", "date", "ret", "market_cap"],
        )
        daily, counts, df = summarize_year(df, carry)
        dailies.append(daily)
        countses.append(counts)
        last_date = df["date"].max()
        carry = df.loc[df["date"] == last_date, ["permno", "date", "market_cap"]]
        del df
    return pd.concat(dailies), pd.concat(countses)


def monthly_market_return_comparison(our_daily, index_daily):
    """Month-by-month comparison of our compounded VW return with CRSP ``vwretd``.

    Returns a frame indexed by month with ``ours``, ``crsp`` and ``diff`` (ours minus CRSP).
    """
    index = index_daily.set_index("date")["vwretd"]
    ours = compound_to_monthly(our_daily["vw_ret"])
    theirs = compound_to_monthly(index)
    both = pd.concat([ours.rename("ours"), theirs.rename("crsp")], axis=1).dropna()
    both["diff"] = both["ours"] - both["crsp"]
    return both


def check_market_return(
    our_daily, index_daily, tol=VALIDATION, start=PAPER_SAMPLE_START
):
    """Compare our monthly VW return with CRSP ``vwretd`` over common months.

    ``index_daily`` is the ``crsp.dsi`` frame (``date``, ``vwretd``). Pass/fail
    uses months from ``start`` (the paper's sample start, the only returns the
    portfolios use); the worst difference over every pulled month is reported
    too (``max_abs_diff_all``) so earlier discrepancies stay visible.
    """
    both = monthly_market_return_comparison(our_daily, index_daily)
    all_diff = both["diff"].abs()
    both = both.loc[both.index >= pd.Timestamp(start).to_period("M")]
    diff = both["diff"].abs()
    corr = float(both["ours"].corr(both["crsp"]))
    return {
        "check": "Market return vs CRSP vwretd (monthly)",
        "months": len(both),
        "max_abs_diff_all": float(all_diff.max()),
        "max_abs_diff": float(diff.max()),
        "mean_abs_diff": float(diff.mean()),
        "correlation": corr,
        "worst_month": str(diff.idxmax()),
        "tolerance": f"max diff <= {tol.mkt_return_abs_monthly}, corr >= {tol.mkt_return_corr_min}",
        "passed": bool(
            diff.max() <= tol.mkt_return_abs_monthly and corr >= tol.mkt_return_corr_min
        ),
    }


def check_trading_days(stock_dates, index_dates, tol=VALIDATION):
    """Every trading day in the independent index must appear in the stock file.

    Returns a summary dict with the missing days (in total, and in March
    2020, the extension's main window).
    """
    stock_dates = pd.DatetimeIndex(stock_dates).unique()
    index_dates = pd.DatetimeIndex(index_dates).unique()
    missing = index_dates.difference(stock_dates)
    march_2020 = stock_dates[(stock_dates >= "2020-03-01") & (stock_dates < "2020-04-01")]
    index_march = index_dates[(index_dates >= "2020-03-01") & (index_dates < "2020-04-01")]
    march_ok = len(index_march) == 0 or len(march_2020) >= tol.march_2020_min_trading_days
    return {
        "check": "Trading days vs CRSP index calendar",
        "index_days": len(index_dates),
        "missing_days": len(missing),
        "first_missing": str(missing.min().date()) if len(missing) else "",
        "march_2020_days": len(march_2020),
        "tolerance": f"missing <= {tol.max_missing_trading_days}, March 2020 days >= {tol.march_2020_min_trading_days}",
        "passed": bool(
            len(missing) <= tol.max_missing_trading_days
            and march_ok
        ),
    }


def monthly_filter_counts(counts):
    """Average daily stock counts into months (columns as in ``summarize_year``)."""
    counts = counts.copy()
    counts["month"] = counts.index.to_period("M")
    return counts.groupby("month")[
        ["stocks_raw", "stocks_with_return", "stocks_with_lag_cap", "eligible"]
    ].mean()


def check_size_filter(counts, tol=VALIDATION, start=PAPER_SAMPLE_START):
    """The filter should remove a stable share each month with enough stocks left.

    Evaluated from ``start`` (the paper's sample start). Earlier months contain
    a known coverage break (NASDAQ stocks enter CRSP in December 1972), which
    is a data fact, not a filter problem.
    """
    monthly = monthly_filter_counts(counts)
    monthly = monthly.loc[monthly.index >= pd.Timestamp(start).to_period("M")]
    removed = 1 - monthly["eligible"] / monthly["stocks_with_lag_cap"]
    jump = removed.diff().abs()
    return {
        "check": "Size filter stability (share removed per month)",
        "mean_share_removed": float(removed.mean()),
        "max_monthly_jump": float(jump.max()),
        "min_eligible_stocks": float(monthly["eligible"].min()),
        "tolerance": f"jump <= {tol.filter_removed_share_max_jump}, eligible >= {tol.min_eligible_stocks}",
        "passed": bool(
            jump.max() <= tol.filter_removed_share_max_jump
            and monthly["eligible"].min() >= tol.min_eligible_stocks
        ),
    }


def calc_sample_attrition(counts, start="1973-11-01"):
    """Observation counts after each filter stage over the paper's sample.

    Stages are cumulative: raw rows, rows with a return, rows with a previous
    day market cap (needed for weights), rows passing the 0.01% size filter.
    """
    window = counts.loc[counts.index >= pd.Timestamp(start)]
    stages = [
        ("Raw CRSP daily stock-days (common stock, NYSE/AMEX/NASDAQ)", "stocks_raw"),
        ("With a non-missing return", "stocks_with_return"),
        ("With a previous-day market cap", "stocks_with_lag_cap"),
        ("Above the 0.01% market-cap filter", "eligible"),
    ]
    rows = [(label, int(window[col].sum())) for label, col in stages]
    table = pd.DataFrame(rows, columns=["Stage", "Stock-days"])
    table["Share of raw"] = table["Stock-days"] / table["Stock-days"].iloc[0]
    return table


def check_net_zero_weights(weights, tol=VALIDATION):
    """Long-short weights (rows = formation dates) must sum to ~0 on every date."""
    net = weights.sum(axis=1).abs()
    return {
        "check": "Long-short weights net to zero",
        "max_abs_net_weight": float(net.max()),
        "tolerance": f"<= {tol.net_weight_abs}",
        "passed": bool(net.max() <= tol.net_weight_abs),
    }


def check_posted_portfolio_correlation(ours, theirs, tol=VALIDATION):
    """Per-anomaly correlation of our portfolio returns with the authors' posted ones."""
    common_cols = [c for c in ours.columns if c in theirs.columns]
    joined_index = ours.index.intersection(theirs.index)
    corrs = pd.Series(
        {c: ours.loc[joined_index, c].corr(theirs.loc[joined_index, c]) for c in common_cols}
    )
    return {
        "check": "Own portfolios vs authors' posted portfolios",
        "n_portfolios": len(corrs),
        "min_corr": float(corrs.min()),
        "median_corr": float(corrs.median()),
        "tolerance": f"min >= {tol.posted_portfolio_corr_min}, median >= {tol.posted_portfolio_median_corr_min}",
        "passed": bool(
            corrs.min() >= tol.posted_portfolio_corr_min
            and corrs.median() >= tol.posted_portfolio_median_corr_min
        ),
    }


def _tex(text):
    """Escape LaTeX special characters in table text."""
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text.replace(">=", "$\\geq$").replace("<=", "$\\leq$")


def _pct(value):
    """Format a share as a LaTeX-safe percentage (a bare % starts a comment)."""
    return f"{value:.1%}".replace("%", "\\%")


def results_table_tex(results):
    """LaTeX table of the check results; the caption states the verdicts found."""
    n_pass = int(results["passed"].sum())
    caption = (
        f"Data validation checks against independent sources, with tolerances fixed "
        f"before the results were computed. {n_pass} of {len(results)} checks passed; "
        f"a failed check is a known gap in the data, not a reason to relax the tolerance."
    )
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small",
        f"\\caption{{{caption}}}", "\\label{tab:validation_results}",
        "\\begin{tabular}{p{4.5cm}p{5.5cm}c}", "\\toprule",
        "Check & Tolerance (fixed in advance) & Result \\\\", "\\midrule",
    ]
    for _, row in results.iterrows():
        verdict = "Pass" if row["passed"] else "Fail"
        lines.append(f"{_tex(row['check'])} & {_tex(row['tolerance'])} & {verdict} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def attrition_table_tex(attrition):
    """LaTeX table of observations remaining after each filter stage."""
    kept = attrition["Share of raw"].iloc[-1]
    caption = (
        f"Stock-days remaining after each filter over the paper's sample (from November "
        f"1973). The 0.01\\% market-cap filter leaves {_pct(kept)} of raw stock-days; "
        f"the rest are stocks too small to matter for the value-weighted portfolios or "
        f"without a return or lagged market cap."
    )
    lines = [
        "\\begin{table}[htbp]", "\\centering",
        f"\\caption{{{caption}}}", "\\label{tab:validation_attrition}",
        "\\begin{tabular}{lrr}", "\\toprule",
        "Stage & Stock-days & Share of raw \\\\", "\\midrule",
    ]
    for _, row in attrition.iterrows():
        lines.append(
            f"{_tex(row['Stage'])} & {int(row['Stock-days']):,} & {_pct(row['Share of raw'])} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def figure_caption_tex(monthly, tol=VALIDATION):
    """Caption text for the eligible-stocks figure, stating what the data show."""
    low = float(monthly["eligible"].min())
    covid = monthly.loc[
        (monthly.index >= pd.Period("2020-02")) & (monthly.index <= pd.Period("2021-12")),
        "eligible",
    ]
    if low >= tol.min_eligible_stocks:
        meaning = (
            "The eligible count never falls below the pre-set minimum, so a change in "
            "model performance during COVID-19 is unlikely to come from a thin sample."
        )
    else:
        meaning = "The eligible count falls below the pre-set minimum in some months, so results there should be read with caution."
    return (
        f"Stocks per day (monthly average) with a market cap and above the 0.01\\% size "
        f"filter. The minimum eligible count is {low:,.0f}; during the COVID-19 window it "
        f"averages {covid.mean():,.0f}. {meaning}"
    )


def build_validation_outputs(data_dir=DATA_DIR, output_dir=OUTPUT_DIR, years=None):
    """Run the CRSP checks on cached data and write the tables and figure.

    Writes to ``output_dir``: ``validation_results.csv`` (one row per check
    with its value, pre-registered tolerance and verdict),
    ``validation_sample_attrition.csv``, ``validation_monthly_counts.csv`` and
    ``validation_eligible_stocks.png``. Returns the results DataFrame.
    """
    import json

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from wrds_outputs import CRSP_DAILY_MANIFEST_FILE

    data_dir, output_dir = Path(data_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if years is None:
        years = json.loads((data_dir / CRSP_DAILY_MANIFEST_FILE).read_text())["years"]

    our_daily, counts = run_daily_validation(years, data_dir)
    index_daily = load_CRSP_daily_index(data_dir)
    index_daily = index_daily.loc[
        (index_daily["date"] >= our_daily.index.min())
        & (index_daily["date"] <= our_daily.index.max())
    ]
    # The first year has no lagged cap on its first day, so skip it.
    our_daily = our_daily.iloc[1:]

    results = pd.DataFrame(
        [
            check_market_return(our_daily, index_daily),
            check_trading_days(counts.index, index_daily["date"]),
            check_size_filter(counts),
        ]
    )
    results.to_csv(output_dir / "validation_results.csv", index=False)
    monthly_market_return_comparison(our_daily, index_daily).to_csv(
        output_dir / "validation_market_return_monthly.csv"
    )
    calc_sample_attrition(counts).to_csv(
        output_dir / "validation_sample_attrition.csv", index=False
    )
    monthly = monthly_filter_counts(counts)
    monthly.to_csv(output_dir / "validation_monthly_counts.csv")

    fig, ax = plt.subplots(figsize=(8, 4))
    x = monthly.index.to_timestamp()
    ax.plot(x, monthly["stocks_with_lag_cap"], label="All stocks with a market cap")
    ax.plot(x, monthly["eligible"], label="Above the 0.01% size filter")
    ax.axvspan(pd.Timestamp("2020-02-01"), pd.Timestamp("2021-12-31"), alpha=0.15, label="COVID-19 window")
    ax.set_ylabel("Stocks per day (monthly average)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "validation_eligible_stocks.png", dpi=200)
    plt.close(fig)

    (output_dir / "validation_results.tex").write_text(results_table_tex(results))
    attrition = calc_sample_attrition(counts)
    (output_dir / "validation_sample_attrition.tex").write_text(
        attrition_table_tex(attrition)
    )
    (output_dir / "validation_figure_caption.tex").write_text(
        figure_caption_tex(monthly)
    )
    return results


if __name__ == "__main__":
    build_validation_outputs()
