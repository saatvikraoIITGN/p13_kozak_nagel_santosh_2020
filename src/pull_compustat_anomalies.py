"""Download annual and quarterly Compustat anomaly inputs."""

from pathlib import Path

import pandas as pd
import wrds

from settings import config


ANNUAL_COLUMNS = """
gvkey datadate seq ceq pstk pstkrv pstkl txditc
at act che lct dlc dltt txp dp ppegt ppent invt
capx sale cogs rect aco intan ao ap lco lo ib
gp revt mib dvt dltis prstkc oancf sstk
""".split()

QUARTERLY_COLUMNS = """
gvkey datadate rdq fyearq fqtr ibq epspxq
atq seqq ceqq pstkq txditcq
""".split()


def pull_compustat_anomalies(data_dir, start_date, end_date):
    """Retrieve fundamentals with historical warmup coverage."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    start = pd.Timestamp(start_date) - pd.DateOffset(years=3)

    db = wrds.Connection(
        wrds_username=config("WRDS_USERNAME", default="", cast=str)
    )

    try:
        datasets = [
            ("annual", "funda", ANNUAL_COLUMNS),
            ("quarterly", "fundq", QUARTERLY_COLUMNS),
        ]

        for name, table, columns in datasets:
            query = f"""
                SELECT {', '.join(columns)}
                FROM comp.{table}
                WHERE indfmt = 'INDL'
                  AND datafmt = 'STD'
                  AND popsrc = 'D'
                  AND consol = 'C'
                  AND datadate BETWEEN %(start)s AND %(end)s
            """

            dates = ["datadate"]
            if name == "quarterly":
                dates.append("rdq")

            frame = db.raw_sql(
                query,
                params={
                    "start": str(start.date()),
                    "end": str(pd.Timestamp(end_date).date()),
                },
                date_cols=dates,
            )

            path = data_dir / f"Compustat_{name}_anomalies.parquet"
            frame.to_parquet(path, index=False)
            print(name, frame.shape, flush=True)

    finally:
        db.close()


if __name__ == "__main__":
    pull_compustat_anomalies(
        config("DATA_DIR"),
        config("START_DATE"),
        config("END_DATE"),
    )
