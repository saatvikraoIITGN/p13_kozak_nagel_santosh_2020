"""Download CRSP inputs for share issuance and security age."""

from pathlib import Path

import wrds
from settings import config


def pull_crsp_supplemental(data_dir, start_date, end_date):
    """Download monthly shares, adjustment factors and listing dates."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    db = wrds.Connection(wrds_username=config("WRDS_USERNAME", default="", cast=str))

    try:
        shares = db.raw_sql("""
            SELECT permno, mthcaldt AS date,
                   shrout, mthcumfacshr
            FROM crsp.msf_v2
            WHERE mthcaldt BETWEEN %(start)s AND %(end)s
        """, params={
            "start": str(start_date),
            "end": str(end_date)
        }, date_cols=["date"])

        shares.to_parquet(
            data_dir / "CRSP_monthly_shares.parquet",
            index=False
        )

        listing = db.raw_sql("""
            SELECT permno, MIN(st_date) AS listing_date
            FROM crsp.stocknames
            GROUP BY permno
        """, date_cols=["listing_date"])

        listing.to_parquet(
            data_dir / "CRSP_listing_dates.parquet",
            index=False
        )

    finally:
        db.close()


if __name__ == "__main__":
    from settings import config
    import pandas as pd

    pull_crsp_supplemental(
        config("DATA_DIR"),
        pd.Timestamp(config("START_DATE"))
        - pd.DateOffset(years=1),
        config("END_DATE")
    )
