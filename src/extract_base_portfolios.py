"""Extract individual portfolios from the interaction returns tables."""

import argparse

from settings import config
from returns_table import (
    load_returns_table,
    save_returns_table,
    returns_table_path,
    portfolio_columns,
    parse_portfolio_name,
)
from assemble_own_returns_table import scale_factors


def rescale_base(table, cols, window):
    """Keep market columns and ``cols``; rescale ``cols`` to the market's volatility over ``window``."""
    base = table[["rme", "rf", "mkt"] + cols].copy()
    factors = scale_factors(base[cols], base["rme"], window)
    base[cols] = base[cols] * factors
    return base


def extract_base(portfolio_set):
    """Extract and rescale the individual managed portfolios."""
    source = returns_table_path(portfolio_set + "inter", "own")
    table = load_returns_table(source)

    cols = [
        c for c in portfolio_columns(table)
        if parse_portfolio_name(c)[0] == "anomaly"
    ]

    expected = 50 if portfolio_set == "anom50" else 80
    assert len(cols) == expected

    start = (
        config("PAPER_ANOMALY_START")
        if portfolio_set == "anom50"
        else table.index.min()
    )
    base = rescale_base(table, cols, (start, config("PAPER_END")))

    target = returns_table_path(portfolio_set, "own")
    save_returns_table(base, target)

    print(target, base.shape)
    print(base.index.min(), base.index.max())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("portfolio_set", choices=["anom50", "wfr80"])
    args = parser.parse_args()
    extract_base(args.portfolio_set)
