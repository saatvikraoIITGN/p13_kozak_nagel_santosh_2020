"""Calculate short interest using historical settlement data."""

from pathlib import Path
import pandas as pd


def short_interest_characteristic(short, shares):
    short = short.copy()
    shares = shares.copy()

    short["date"] = (
        short["datadate"] + pd.offsets.MonthEnd(0)
    )

    short = short.sort_values("datadate")
    short = short.drop_duplicates(
        ["permno", "date"], keep="last"
    )

    shares["date"] = (
        shares["date"] + pd.offsets.MonthEnd(0)
    )

    merged = short.merge(
        shares[["permno", "date", "shrout"]],
        on=["permno", "date"],
        how="inner",
        validate="one_to_one"
    )

    merged["shortint"] = (
        merged["shortint"]
        / (1000 * merged["shrout"].where(
            merged["shrout"] > 0
        ))
    )

    # Allow one month for public dissemination.
    merged["date"] += pd.offsets.MonthEnd(1)

    return merged.set_index(
        ["date", "permno"]
    )[["shortint"]].sort_index()


def build_short_interest(data_dir):
    data_dir = Path(data_dir)

    short = pd.read_parquet(
        data_dir / "Compustat_short_interest.parquet"
    )

    shares = pd.read_parquet(
        data_dir / "CRSP_monthly_shares.parquet"
    )

    result = short_interest_characteristic(short, shares)

    assert result.index.is_unique

    print(result.shape)
    print(result.describe())
    print(result.notna().sum())

    result.to_parquet(
        data_dir / "short_interest_characteristic.parquet"
    )

    print("Saved successfully.")


if __name__ == "__main__":
    from settings import config

    build_short_interest(config("DATA_DIR"))
