"""Tests for the Fama-French 49 industry mapping (no network)."""

import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from pull_ff_industries import (
    parse_siccodes,
    pull_ff49_sic_ranges,
    sic_to_ff49,
    validate_ranges,
)

SAMPLE = (
    " 1 Agric  Agriculture\r\n"
    "          0100-0199 Agricultural production - crops\r\n"
    "          0700-0799 Agricultural services\r\n"
    "\r\n"
    " 2 Food   Food Products\r\n"
    "          2000-2009 Food and kindred products\r\n"
    "          2095-2095 Roasted coffee\r\n"
    "\r\n"
    "49 Other  Almost Nothing\r\n"
    "          4950-4959 Sanitary services\r\n"
)


def test_parse_reads_headers_ranges_and_crlf():
    ranges = parse_siccodes(SAMPLE)
    assert ranges[["lo", "hi", "industry"]].values.tolist() == [
        [100, 199, 1], [700, 799, 1], [2000, 2009, 2], [2095, 2095, 2], [4950, 4959, 49],
    ]
    assert ranges.loc[0, "short"] == "Agric" and ranges.loc[4, "name"] == "Almost Nothing"


def test_sic_lookup_maps_inside_ranges_and_leaves_gaps_missing():
    ranges = parse_siccodes(SAMPLE)
    out = sic_to_ff49([100, 199, 200, 2005, 2095, 4955, 9999, np.nan, -1], ranges)
    assert out.iloc[0] == 1 and out.iloc[1] == 1  # range ends are inclusive
    assert np.isnan(out.iloc[2])  # gap between ranges
    assert out.iloc[3] == 2 and out.iloc[4] == 2 and out.iloc[5] == 49
    assert np.isnan(out.iloc[6]) and np.isnan(out.iloc[7]) and np.isnan(out.iloc[8])


def test_overlapping_ranges_and_orphan_ranges_are_rejected():
    overlap = SAMPLE.replace("2095-2095", "2005-2095")
    with pytest.raises(ValueError, match="overlapping"):
        parse_siccodes(overlap)
    with pytest.raises(ValueError, match="before any industry"):
        parse_siccodes("          0100-0199 orphan\r\n")
    with pytest.raises(ValueError, match="hi < lo"):
        parse_siccodes(" 1 Agric  Agriculture\r\n          0200-0100 backwards\r\n")


def test_validation_requires_all_49_industries():
    with pytest.raises(ValueError, match="Expected 49"):
        validate_ranges(parse_siccodes(SAMPLE))


def test_download_unzips_parses_and_validates():
    lines = []
    for i in range(1, 50):
        lines += [f"{i:2d} Ind{i:02d}  Industry {i}", f"          {i * 100:04d}-{i * 100 + 99:04d} range {i}", ""]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Siccodes49.txt", "\r\n".join(lines))

    class Response:
        content = buffer.getvalue()

        def raise_for_status(self):
            pass

    class Session:
        def get(self, url, timeout):
            return Response()

    ranges = pull_ff49_sic_ranges(session=Session())
    assert ranges["industry"].nunique() == 49 and len(ranges) == 49
