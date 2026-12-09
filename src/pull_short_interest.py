"""Download historical short interest matched to CRSP securities."""

from pathlib import Path
import pandas as pd
import wrds
from settings import config


def pull_short_interest(data_dir, end_date):
    db = wrds.Connection(wrds_username=config("WRDS_USERNAME", default="", cast=str))

    try:
        query = """
        WITH short_data AS (
            SELECT gvkey, iid, datadate, shortint
            FROM comp.sec_shortint_legacy
            WHERE datadate < '2006-07-01'

            UNION ALL

            SELECT gvkey, iid, datadate, shortint
            FROM comp.sec_shortint
            WHERE datadate >= '2006-07-01'
        )
        SELECT s.gvkey, s.iid, s.datadate,
               s.shortint, l.lpermno AS permno
        FROM short_data s
        JOIN crsp.ccmxpf_lnkhist l
          ON s.gvkey = l.gvkey
         AND s.iid = l.liid
         AND s.datadate >= l.linkdt
         AND (s.datadate <= l.linkenddt
              OR l.linkenddt IS NULL)
        WHERE l.linktype IN ('LC', 'LU')
          AND l.lpermno IS NOT NULL
          AND s.datadate <= %(end)s
          AND s.shortint >= 0
        """

        data = db.raw_sql(
            query,
            params={"end": str(pd.Timestamp(end_date).date())},
            date_cols=["datadate"]
        )

        data = data.drop_duplicates()
        data["permno"] = data["permno"].astype(int)

        print(data.shape)
        print(data.head())
        print(data["datadate"].agg(["min", "max"]))
        print("Duplicate security-dates:",
              data.duplicated(["permno", "datadate"]).sum())

        data.to_parquet(
            Path(data_dir) / "Compustat_short_interest.parquet",
            index=False
        )

        print("Saved successfully.")

    finally:
        db.close()


if __name__ == "__main__":
    from settings import config

    pull_short_interest(
        config("DATA_DIR"),
        config("END_DATE")
    )
