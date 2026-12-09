"""Clean daily Fama-French 25 portfolio and market return data."""

from pathlib import Path

import numpy as np
import pandas as pd

from scs_estimator import demarket, devol
from settings import PAPER_END, PAPER_FF25_START, config
from wrds_outputs import KOZAK_DIR_NAME

DATA_DIR = Path(config("DATA_DIR")) / KOZAK_DIR_NAME
FF25_PORTFOLIOS = "25_Portfolios_5x5_Daily_average_value_weighted_returns_daily.csv"
FF25_FACTORS = "F-F_Research_Data_Factors_daily.csv"


def load_ff25(data_dir=DATA_DIR):
    """Load and merge daily portfolio returns and market factors."""

    portfolios = pd.read_csv(data_dir / FF25_PORTFOLIOS)

    factors = pd.read_csv(data_dir / FF25_FACTORS)

    # Convert dates to datetime
    portfolios["Date"] = pd.to_datetime(portfolios["Date"])
    factors["Date"] = pd.to_datetime(factors["Date"])

    # Merge by date
    data = portfolios.merge(
        factors[["Date", "Mkt-RF", "RF", "SMB", "HML"]],
        on="Date",
        validate="one_to_one",
    )

    # Restrict to the paper's sample period
    data = data.set_index("Date").sort_index()
    data = data.loc[PAPER_FF25_START:PAPER_END]

    # Replace Fama-French missing value codes
    data = data.replace([-99.99, -999], np.nan)

    # Convert percentages to decimal returns
    data = data / 100

    # Get the names of the 25 portfolio columns
    portfolio_columns = portfolios.columns.drop("Date")

    # Subtract the risk-free rate from each portfolio
    data[portfolio_columns] = data[portfolio_columns].sub(data["RF"], axis=0)

    return data


def prepare_ff25(data_dir=DATA_DIR):
    """Return cleaned FF25 returns, the market, and market-neutral SMB/HML."""

    data = load_ff25(data_dir).dropna()

    # Separate portfolio returns and market excess returns
    returns = data.drop(columns=["Mkt-RF", "RF", "SMB", "HML"])
    market = data["Mkt-RF"]

    # Remove market exposure
    returns, _ = demarket(returns, market)
    # SMB and HML are already long-short returns. Keep their original scale.
    factors, _ = demarket(data[["SMB", "HML"]], market)

    # Rescale portfolio volatility to match market volatility
    returns = devol(returns, market)

    return returns, market, factors


if __name__ == "__main__":
    returns, market, _ = prepare_ff25()

    print("Portfolio standard deviations:")
    print(returns.std(axis=0, ddof=1))

    print("Market standard deviation:")
    print(market.std())
