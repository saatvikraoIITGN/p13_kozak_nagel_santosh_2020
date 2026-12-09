"""Download and parse Ken French's 49-industry SIC mapping (no WRDS needed).

Four of the 50 anomalies (industry momentum and the industry reversals) assign
each stock to one of the Fama-French 49 industries by SIC code. Ken French
publishes the mapping as a text file of SIC ranges
(``Siccodes49.zip`` in his data library). This module downloads and validates
it, parses it to a table of ranges, and maps SIC codes to industries.

Format of the text file: an industry header line (``" 1 Agric  Agriculture"``)
followed by indented ``"0100-0199 description"`` range lines.

SIC codes that fall in no listed range map to NaN; deciding how to treat them
(for example as the "Other" industry) is left to the characteristic code.
"""

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from settings import config
from wrds_outputs import FF49_SIC_FILE

DATA_DIR = Path(config("DATA_DIR"))

FF49_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Siccodes49.zip"
EXPECTED_INDUSTRIES = 49

_HEADER = re.compile(r"^\s*(\d{1,2})\s+(\S+)\s+(.*\S)\s*$")
_RANGE = re.compile(r"^\s+(\d{4})-(\d{4})\s+(.*\S)?\s*$")


def parse_siccodes(text):
    """Parse the SIC-range text into a DataFrame (``lo``, ``hi``, ``industry``, ``short``, ``name``).

    Raises ValueError if a range appears before any industry header, if a
    range has ``hi < lo``, or if ranges overlap (a SIC code would then belong
    to two industries).
    """
    rows = []
    current = None
    for line in text.replace("\r", "").split("\n"):
        if not line.strip():
            continue
        range_match = _RANGE.match(line)
        if range_match:
            if current is None:
                raise ValueError("SIC range found before any industry header.")
            lo, hi = int(range_match.group(1)), int(range_match.group(2))
            if hi < lo:
                raise ValueError(f"Range {lo}-{hi} has hi < lo.")
            rows.append({"lo": lo, "hi": hi, **current})
            continue
        header = _HEADER.match(line)
        if header:
            current = {"industry": int(header.group(1)), "short": header.group(2), "name": header.group(3)}
    ranges = pd.DataFrame(rows).sort_values("lo", ignore_index=True)
    overlap = ranges["lo"].iloc[1:].to_numpy() <= ranges["hi"].iloc[:-1].to_numpy()
    if overlap.any():
        raise ValueError(f"{int(overlap.sum())} overlapping SIC ranges.")
    return ranges


def validate_ranges(ranges):
    """Raise ValueError unless the table has all 49 industries and sane SIC bounds."""
    if ranges["industry"].nunique() != EXPECTED_INDUSTRIES:
        raise ValueError(
            f"Expected {EXPECTED_INDUSTRIES} industries, found {ranges['industry'].nunique()}."
        )
    if set(ranges["industry"]) != set(range(1, EXPECTED_INDUSTRIES + 1)):
        raise ValueError("Industry numbers must be 1..49.")
    if ranges["lo"].min() < 0 or ranges["hi"].max() > 9999:
        raise ValueError("SIC codes must be between 0 and 9999.")


def pull_ff49_sic_ranges(session=None):
    """Download Ken French's ``Siccodes49.zip`` and return the validated range table."""
    import requests

    response = (session or requests).get(FF49_URL, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = [n for n in archive.namelist() if n.lower().endswith(".txt")]
        if len(names) != 1:
            raise ValueError(f"Expected one .txt file in the archive, found {names}.")
        text = archive.read(names[0]).decode("latin-1")
    ranges = parse_siccodes(text)
    validate_ranges(ranges)
    return ranges


def sic_to_ff49(sic, ranges):
    """Fama-French 49 industry number for each SIC code (NaN if unmapped or missing).

    ``sic`` is a Series or array of integer-like SIC codes.
    """
    sic = pd.Series(sic, dtype="float64")
    codes = sic.to_numpy()
    position = np.searchsorted(ranges["lo"].to_numpy(), np.nan_to_num(codes, nan=-1), side="right") - 1
    valid = (~np.isnan(codes)) & (position >= 0)
    hi = ranges["hi"].to_numpy()[np.clip(position, 0, len(ranges) - 1)]
    inside = valid & (codes <= hi)
    industry = ranges["industry"].to_numpy()[np.clip(position, 0, len(ranges) - 1)]
    return pd.Series(np.where(inside, industry, np.nan), index=sic.index)


def load_ff49_sic_ranges(data_dir=DATA_DIR):
    """Load the cached SIC-range table."""
    return pd.read_parquet(Path(data_dir) / FF49_SIC_FILE)


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    pull_ff49_sic_ranges().to_parquet(DATA_DIR / FF49_SIC_FILE)
