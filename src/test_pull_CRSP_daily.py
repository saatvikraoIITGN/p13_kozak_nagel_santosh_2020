"""Tests for the CRSP daily pull that do not need WRDS access."""

import pandas as pd
import pytest

from pull_CRSP_daily import (
    DAILY_COLUMN_RENAMES,
    build_daily_query,
    daily_year_path,
    load_CRSP_daily,
    years_between,
)


def test_years_between_is_inclusive():
    assert years_between("1973-11-01", "1975-02-01") == [1973, 1974, 1975]
    assert years_between(pd.Timestamp("2020-01-01"), pd.Timestamp("2020-12-31")) == [2020]


def test_daily_query_has_year_bounds_and_universe_filters():
    query = build_daily_query(2020)
    assert "BETWEEN '2020-01-01' AND '2020-12-31'" in query
    assert "securitytype = 'EQTY'" in query
    assert "securitysubtype = 'COM'" in query
    assert "primaryexch IN ('N', 'A', 'Q')" in query
    for raw in DAILY_COLUMN_RENAMES:
        assert raw in query


def test_load_concatenates_years_in_manifest(tmp_path):
    (tmp_path / "CRSP_daily").mkdir()
    for year in (2019, 2020):
        frame = pd.DataFrame({"permno": [1], "date": [pd.Timestamp(f"{year}-06-01")]})
        frame.to_parquet(daily_year_path(year, tmp_path))
    (tmp_path / "CRSP_daily_manifest.json").write_text('{"years": [2019, 2020]}')
    loaded = load_CRSP_daily(data_dir=tmp_path)
    assert loaded["date"].dt.year.tolist() == [2019, 2020]
    assert len(load_CRSP_daily(years=[2020], data_dir=tmp_path)) == 1


def test_load_missing_year_fails_loudly(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_CRSP_daily(years=[1999], data_dir=tmp_path)
