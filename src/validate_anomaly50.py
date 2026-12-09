"""Validate all 50 own-build portfolios against the authors' returns."""

from settings import config
from returns_table import (
    load_returns_table,
    from_date_column,
    portfolio_columns,
    returns_table_path,
)
from reference_portfolios import load_author_anomaly_portfolios
from compare_with_posted import compare_portfolios


def run():
    """Compare and save portfolio-level validation results."""
    data_dir = config("DATA_DIR")
    output_dir = config("OUTPUT_DIR")
    output_dir.mkdir(parents=True, exist_ok=True)

    ours = load_returns_table(
        returns_table_path("anom50", "own")
    )

    posted = from_date_column(
        load_author_anomaly_portfolios(
            data_dir / "kozak" / "managed_portfolios_anom_d_50.csv"
        )
    )

    comparison = compare_portfolios(
        ours[portfolio_columns(ours)], posted
    )

    assert len(comparison) == 50

    comparison.to_csv(output_dir / "anomaly50_validation.csv")

    print(comparison.round(3))
    print("Average correlation:", comparison["correlation"].mean())


if __name__ == "__main__":
    run()
