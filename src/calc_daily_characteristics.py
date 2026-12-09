
"""Construct daily regression-based anomaly characteristics.

Definitions follow the authors' anomaly documentation for Kozak et al.
(2020), "Shrinking the Cross-Section."

Implemented characteristics:

- ivol: standard deviation of residuals from a daily Fama-French
  three-factor regression over the preceding three calendar months.
- beta: slope coefficient from a regression of daily stock returns
  on the CRSP equal-weighted market return over the preceding 60
  calendar months, requiring at least 36 observed months.

Timing follows the existing portfolio construction convention:
characteristics computed at formation month m use observations
through the end of month m and predict returns in month m + 1.

Daily returns and factors are expressed in decimal units.
Missing regression inputs are excluded rather than filled with zeros.

The minimum of 40 daily observations for ivol is an implementation
choice because the authors do not specify a minimum threshold.

Data sources:
- CRSP daily stock returns.
- CRSP daily equal-weighted market index (ewretd).
- Daily Fama-French market, size, value and risk-free returns.

The cached CRSP daily index ends in December 2024. Beta estimates
after the final available market month are set to NaN rather than
calculated using stale market data.
"""

import numpy as np
import pandas as pd


IMPLEMENTED = ["ivol", "betaarb"]


def ivol(stock):
    """Estimate idiosyncratic volatility from daily stock returns.

    Regress daily excess stock returns on the Fama-French market,
    size and value factors, including an intercept.

    Parameters
    ----------
    stock : pd.DataFrame
        Daily observations for one stock over a three-month window.
        Required columns: ret, rf, mktrf, smb and hml.

    Returns
    -------
    float
        Sample standard deviation of the regression residuals,
        in daily return units. Returns NaN if fewer than 40 complete
        observations are available or the regression is rank deficient.
    """
    stock = stock[["ret", "rf", "mktrf", "smb", "hml"]].dropna()

    if len(stock) < 40:
        return np.nan

    y = (stock["ret"] - stock["rf"]).to_numpy()
    X = stock[["mktrf", "smb", "hml"]].to_numpy()
    X = np.column_stack([np.ones(len(X)), X])

    coefficients, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)

    if rank < X.shape[1]:
        return np.nan

    residuals = y - X @ coefficients

    return np.std(residuals, ddof=1)


def beta(stock):
    """Estimate market beta relative to the CRSP equal-weighted index.

    Calculate the OLS slope as the covariance of daily stock and
    market returns divided by the variance of daily market returns.

    Parameters
    ----------
    stock : pd.DataFrame
        Daily observations for one stock over a 60-month window.
        Required columns: date, ret and ewretd.

    Returns
    -------
    float
        Estimated market beta. Returns NaN if fewer than 36 distinct
        calendar months contain complete observations or if market
        return variance is zero.
    """
    stock = stock[["date", "ret", "ewretd"]].dropna()

    if stock["date"].dt.to_period("M").nunique() < 36:
        return np.nan

    variance = stock["ewretd"].var()

    if variance <= 0:
        return np.nan

    return stock["ret"].cov(stock["ewretd"]) / variance


def daily_characteristics(daily, factors, market, months):
    """Construct regression-based characteristics at each formation month.

    Merge daily stock returns with Fama-French factors and CRSP
    equal-weighted market returns by trading date.

    For each formation month, estimate ivol using the preceding
    three calendar months and beta using the preceding 60 calendar
    months. Both windows include the formation month but exclude
    subsequent observations.

    Parameters
    ----------
    daily : pd.DataFrame
        Daily stock observations with permno, date and ret columns.
    factors : pd.DataFrame
        Daily Fama-French factors with date, mktrf, smb, hml and rf.
    market : pd.DataFrame
        Daily CRSP index observations with date and ewretd.
    months : iterable of pd.Timestamp
        Month-end formation dates at which characteristics are estimated.

    Returns
    -------
    pd.DataFrame
        Monthly characteristics indexed by (date, permno), with
        columns ivol and beta. Beta is missing for formation months
        beyond the available CRSP market index coverage.

    Notes
    -----
    No portfolio weights or size filters are applied here.
    These are handled separately by the portfolio construction engine.

    This implementation is intended for bounded data chunks rather
    than loading the entire CRSP daily history into memory.
    """
    daily = daily.merge(
        factors[["date", "mktrf", "smb", "hml", "rf"]],
        on="date",
        how="left",
        validate="many_to_one",
    )

    daily = daily.merge(
        market[["date", "ewretd"]],
        on="date",
        how="left",
        validate="many_to_one",
    )

    # Identify the final month with available market index data.
    last_market_month = (
        market.loc[market["ewretd"].notna(), "date"].max()
        + pd.offsets.MonthEnd(0)
    )

    pieces = []

    for month in months:
        month = pd.Timestamp(month)

        # Previous three months, through formation month.
        vol_start = month - pd.offsets.MonthEnd(3)

        vol_window = daily.loc[
            (daily["date"] > vol_start)
            & (daily["date"] <= month)
        ]

        # Previous 60 months, through formation month.
        beta_start = month - pd.offsets.MonthEnd(60)

        beta_window = daily.loc[
            (daily["date"] > beta_start)
            & (daily["date"] <= month)
        ]

        vol_values = vol_window.groupby("permno")[
            ["ret", "rf", "mktrf", "smb", "hml"]
        ].apply(ivol)

        beta_values = beta_window.groupby("permno")[
            ["date", "ret", "ewretd"]
        ].apply(beta)

        result = pd.DataFrame({
            "ivol": vol_values,
            "betaarb": beta_values,
        })

        # Prevent beta estimates based on stale market index data.
        if pd.isna(last_market_month) or month > last_market_month:
            result["betaarb"] = np.nan

        result["date"] = month
        pieces.append(result.reset_index())

    return (
        pd.concat(pieces, ignore_index=True)
        .set_index(["date", "permno"])
        .sort_index()
    )



def monthly_beta_statistics(daily, market):
    """Aggregate daily regression inputs into monthly sufficient statistics.

    These statistics allow market beta to be estimated over rolling
    windows without repeatedly loading individual daily observations.

    Parameters
    ----------
    daily : pd.DataFrame
        Daily stock observations with permno, date and ret columns.
    market : pd.DataFrame
        Daily CRSP equal-weighted index with date and ewretd columns.

    Returns
    -------
    pd.DataFrame
        One row per stock and calendar month containing the number
        of complete observations, sums of stock and market returns,
        sum of squared market returns and sum of cross-products.

    Notes
    -----
    Only observations with both stock and market returns are included.
    No portfolio filters or weights are applied.
    """
    data = daily[["permno", "date", "ret"]].merge(
        market[["date", "ewretd"]],
        on="date",
        how="inner",
        validate="many_to_one",
    )

    data = data.dropna(subset=["ret", "ewretd"])

    data["month"] = data["date"] + pd.offsets.MonthEnd(0)
    data["market_squared"] = data["ewretd"] ** 2
    data["cross_product"] = data["ret"] * data["ewretd"]

    return data.groupby(["permno", "month"]).agg(
        n=("ret", "count"),
        sum_stock=("ret", "sum"),
        sum_market=("ewretd", "sum"),
        sum_market_squared=("market_squared", "sum"),
        sum_cross=("cross_product", "sum"),
    ).reset_index()



def rolling_beta(statistics):
    """Estimate rolling market beta from monthly sufficient statistics.

    Calculate the OLS slope using daily return statistics aggregated
    over the preceding 60 calendar months, including the formation
    month. Require at least 36 months with valid daily observations.

    Parameters
    ----------
    statistics : pd.DataFrame
        Monthly regression statistics produced by
        monthly_beta_statistics().

    Returns
    -------
    pd.Series
        Estimated beta indexed by (date, permno), named betaarb.
        Missing values indicate insufficient historical coverage
        or zero market return variance.

    Notes
    -----
    Missing calendar months are explicitly included so that the
    rolling window represents calendar months rather than the
    last 60 available observations.

    The resulting estimates apply to returns in the month following
    formation, consistent with the existing portfolio engine.
    """
    pieces = []

    for permno, stock in statistics.groupby("permno"):
        stock = stock.set_index("month").sort_index()

        months = pd.date_range(
            stock.index.min(),
            stock.index.max(),
            freq="ME",
        )

        stock = stock.reindex(months)

        # Count months containing valid daily observations.
        observed = stock["n"].notna()
        month_count = observed.rolling(60, min_periods=1).sum()

        # Aggregate daily statistics over 60 calendar months.
        totals = stock.fillna(0).rolling(60, min_periods=1).sum()

        n = totals["n"].replace(0, np.nan)

        numerator = (
            totals["sum_cross"]
            - totals["sum_stock"] * totals["sum_market"] / n
        )

        denominator = (
            totals["sum_market_squared"]
            - totals["sum_market"] ** 2 / n
        )

        estimates = numerator / denominator.where(denominator > 0)

        estimates = estimates.where(
            (month_count >= 36) & observed
        )

        result = pd.DataFrame({
            "date": months,
            "permno": permno,
            "betaarb": estimates.to_numpy(),
        })

        pieces.append(result)

    if not pieces:
        index = pd.MultiIndex.from_arrays(
            [[], []], names=["date", "permno"]
        )
        return pd.Series(index=index, dtype=float, name="betaarb")

    return (
        pd.concat(pieces, ignore_index=True)
        .set_index(["date", "permno"])["betaarb"]
        .sort_index()
    )



def monthly_ivol_statistics(daily, factors):
    """Aggregate daily FF3 regression inputs by stock and calendar month.

    Parameters
    ----------
    daily : pd.DataFrame
        Daily stock returns with permno, date and ret columns.
    factors : pd.DataFrame
        Daily Fama-French factors and risk-free returns.

    Returns
    -------
    pd.DataFrame
        Monthly sums and cross-products sufficient to estimate
        the daily three-factor regression with an intercept.

    Notes
    -----
    The dependent variable is the daily excess stock return.
    Only complete regression observations are included.
    """
    data = daily[["permno", "date", "ret"]].merge(
        factors[["date", "rf", "mktrf", "smb", "hml"]],
        on="date",
        how="inner",
        validate="many_to_one",
    )

    data = data.dropna().copy()
    data["month"] = data["date"] + pd.offsets.MonthEnd(0)
    data["y"] = data["ret"] - data["rf"]
    data["constant"] = 1.0

    variables = ["constant", "mktrf", "smb", "hml", "y"]
    columns = []

    for i, first in enumerate(variables):
        for second in variables[i:]:
            name = f"{first}_{second}"
            data[name] = data[first] * data[second]
            columns.append(name)

    return (
        data.groupby(["permno", "month"])[columns]
        .sum()
        .reset_index()
    )


def rolling_ivol(statistics):
    """Estimate idiosyncratic volatility over three calendar months.

    Parameters
    ----------
    statistics : pd.DataFrame
        Monthly cross-products from monthly_ivol_statistics().

    Returns
    -------
    pd.Series
        Daily residual standard deviation indexed by
        formation date and permno.

    Notes
    -----
    Uses the same daily OLS regression as ivol(), but reconstructs
    its inputs from monthly cross-products. Requires at least 40
    complete daily observations and a full-rank regression matrix.

    Estimates are used for the following month's portfolio returns.
    """
    variables = ["constant", "mktrf", "smb", "hml", "y"]
    pieces = []

    for permno, stock in statistics.groupby("permno"):
        stock = stock.drop(columns="permno")
        stock = stock.set_index("month").sort_index()

        months = pd.date_range(
            stock.index.min(),
            stock.index.max(),
            freq="ME",
        )

        stock = stock.reindex(months)
        observed = stock["constant_constant"].notna()

        totals = stock.fillna(0).rolling(
            3, min_periods=1
        ).sum()

        matrices = np.zeros((len(months), 5, 5))

        for i, first in enumerate(variables):
            for j in range(i, len(variables)):
                second = variables[j]
                values = totals[f"{first}_{second}"].to_numpy()

                matrices[:, i, j] = values
                matrices[:, j, i] = values

        n = matrices[:, 0, 0]
        xtx = matrices[:, :4, :4]
        xty = matrices[:, :4, 4]
        yty = matrices[:, 4, 4]

        estimates = np.full(len(months), np.nan)

        valid = (
            (n >= 40)
            & observed.to_numpy()
            & (np.linalg.matrix_rank(xtx) == 4)
        )

        if valid.any():
            coefficients = np.linalg.solve(
                xtx[valid],
                xty[valid, :, None],
            ).squeeze(-1)

            sse = yty[valid] - np.sum(
                coefficients * xty[valid], axis=1
            )

            estimates[valid] = np.sqrt(
                np.maximum(sse, 0) / (n[valid] - 1)
            )

        pieces.append(pd.DataFrame({
            "date": months,
            "permno": permno,
            "ivol": estimates,
        }))

    if not pieces:
        index = pd.MultiIndex.from_arrays(
            [[], []], names=["date", "permno"]
        )
        return pd.Series(index=index, dtype=float, name="ivol")

    return (
        pd.concat(pieces, ignore_index=True)
        .set_index(["date", "permno"])["ivol"]
        .sort_index()
    )


def build_daily_characteristics(years, loader, factors, market):
    """Build monthly idiosyncratic volatility and market beta.

    Parameters
    ----------
    years : iterable of int
        Calendar years of daily CRSP observations.
    loader : callable
        Function accepting a year and list of columns.
    factors : pd.DataFrame
        Daily Fama-French factors with a date column.
    market : pd.DataFrame
        Daily CRSP equal-weighted market returns.

    Returns
    -------
    pd.DataFrame
        Characteristics indexed by formation date and permno.

    Notes
    -----
    Daily observations are aggregated one year at a time
    to limit memory usage. Rolling estimates are calculated
    after combining the monthly sufficient statistics.
    """
    beta_parts = []
    ivol_parts = []

    for year in sorted(set(years)):
        print(f"Daily characteristics: {year}", flush=True)

        daily = loader(year, ["permno", "date", "ret"])

        beta_parts.append(
            monthly_beta_statistics(daily, market)
        )
        ivol_parts.append(
            monthly_ivol_statistics(daily, factors)
        )

        del daily

    beta_values = rolling_beta(
        pd.concat(beta_parts, ignore_index=True)
    )
    ivol_values = rolling_ivol(
        pd.concat(ivol_parts, ignore_index=True)
    )

    return pd.concat(
        [ivol_values, beta_values], axis=1
    ).sort_index()
