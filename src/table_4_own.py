"""Replicate the remaining Table 4 rows using own-build portfolios."""

import argparse
from settings import config
from returns_table import (
    load_returns_table,
    returns_table_path,
    portfolio_columns,
    complete_cases,
)
from paper_values import TABLE_4
from replication_tolerances import OWN_BUILD


def normalize_by_training(table, cols, train_end="2004-12-31"):
    """Scale portfolio columns to the market's volatility using training rows only."""
    train = table.loc[:train_end]
    scale = train["rme"].std() / train[cols].std()
    table = table.copy()
    table[cols] = table[cols] * scale
    return table


def run(portfolio_set):
    """Estimate and compare one own-build Table 4 row."""
    # Imported here because table_4 is provided by a separate PR (#63).
    from table_4 import (
        table_4_row,
        load_french_factors,
        compare_table_4_row,
    )

    rows = {
        "wfr80": "80 WFR portfolios",
        "anom50inter": "1,375 interactions of anomalies",
    }

    table = load_returns_table(
        returns_table_path(portfolio_set, "own")
    )

    if portfolio_set == "anom50inter":
        table = table.loc["1974-02-01":]

    table = complete_cases(table.loc[:"2017-12-31"],
                           include_market=True)

    cols = portfolio_columns(table)

    assert len(cols) == (
        80 if portfolio_set == "wfr80" else 1375
    )

    # Normalize using training observations only.
    table = normalize_by_training(table, cols)

    factors = load_french_factors(
        config("DATA_DIR") / "kozak"
    )

    print("Estimating:", rows[portfolio_set], flush=True)

    row, details = table_4_row(table, factors)

    comparison = compare_table_4_row(
        row, TABLE_4[rows[portfolio_set]], OWN_BUILD
    )

    output = config("OUTPUT_DIR")
    output.mkdir(parents=True, exist_ok=True)

    comparison.to_csv(
        output / f"table_4_{portfolio_set}.csv",
        index=False
    )

    print(comparison.round(3).to_string(index=False))
    print("Training days:", details["n_train"])
    print("Testing days:", details["n_test"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "portfolio_set",
        choices=["wfr80", "anom50inter"]
    )
    run(parser.parse_args().portfolio_set)
