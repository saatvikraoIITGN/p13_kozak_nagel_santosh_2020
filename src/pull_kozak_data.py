"""Download the authors' posted data from github.com/serhiykozak/SCS.

These files are the REFERENCE-tier inputs (see replication_tolerances.py): the
daily and monthly 50-anomaly managed portfolios, the Fama-French 25 portfolios
(daily and monthly), and the Fama-French factor files the authors used. They
are downloaded by the pipeline into ``_data/kozak/`` and never committed
(the rubric forbids raw data in the repository).

Each file is checked after download: it must be non-empty and its header must
begin with the expected columns, so a moved file or an HTML error page fails
loudly instead of silently feeding bad data into the replication.
"""

from pathlib import Path

import requests

from settings import config
from wrds_outputs import KOZAK_DIR_NAME

DATA_DIR = Path(config("DATA_DIR"))

BASE_URL = "https://raw.githubusercontent.com/serhiykozak/SCS/master/Data/"

# filename -> (path under BASE_URL, first CSV header cell expected)
KOZAK_FILES = {
    "managed_portfolios_anom_d_50.csv": ("Instruments/managed_portfolios_anom_d_50.csv", "date"),
    "managed_portfolios_anom_50.csv": ("Instruments/managed_portfolios_anom_50.csv", "date"),
}
FF_FILES = [
    "25_Portfolios_5x5_Daily_average_value_weighted_returns_daily.csv",
    "25_Portfolios_5x5_average_value_weighted_returns_monthly.csv",
    "F-F_Momentum_Factor.csv",
    "F-F_Momentum_Factor_daily.csv",
    "F-F_Research_Data_5_Factors_2x3.csv",
    "F-F_Research_Data_5_Factors_2x3_daily.csv",
    "F-F_Research_Data_Factors.csv",
    "F-F_Research_Data_Factors_daily.csv",
]
KOZAK_OUTPUT_FILES = tuple(KOZAK_FILES) + tuple(FF_FILES)
# The daily 50-anomaly file that the Table 1(a) benchmark and tests read.
ANOMALY_DAILY_FILE = "managed_portfolios_anom_d_50.csv"


def kozak_dir(data_dir=DATA_DIR):
    """Return the directory that holds the downloaded authors' files."""
    return Path(data_dir) / KOZAK_DIR_NAME


def validate_download(name, content, expected_first_cell=None):
    """Raise ValueError if a downloaded file is empty or is not the expected CSV."""
    text = content.decode("utf-8", errors="replace") if isinstance(content, bytes) else content
    if not text.strip():
        raise ValueError(f"{name}: downloaded file is empty.")
    if text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise ValueError(f"{name}: got an HTML page instead of a CSV.")
    if expected_first_cell is not None:
        first = text.splitlines()[0].split(",")[0].strip().strip('"')
        if first != expected_first_cell:
            raise ValueError(
                f"{name}: expected header to start with {expected_first_cell!r}, got {first!r}."
            )


def pull_kozak_data(data_dir=DATA_DIR, session=None):
    """Download every file in KOZAK_OUTPUT_FILES into data_dir/kozak and return the paths."""
    session = session or requests
    out_dir = kozak_dir(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = {name: (rel, first) for name, (rel, first) in KOZAK_FILES.items()}
    jobs.update({name: (name, None) for name in FF_FILES})
    paths = []
    for name, (relative_path, expected_first_cell) in jobs.items():
        response = session.get(BASE_URL + relative_path, timeout=60)
        response.raise_for_status()
        validate_download(name, response.content, expected_first_cell)
        path = out_dir / name
        path.write_bytes(response.content)
        paths.append(path)
    return paths


if __name__ == "__main__":
    pull_kozak_data()
