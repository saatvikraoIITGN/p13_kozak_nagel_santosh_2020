"""Tests for the CRSP daily pull that do not need WRDS access."""

import pandas as pd
import pytest

from settings import config

from pull_CRSP_daily import (
    DAILY_COLUMN_RENAMES,
    build_daily_query,
    daily_year_path,
    load_CRSP_daily,
    pull_CRSP_daily,
    pull_CRSP_daily_index,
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


def test_daily_pull_covers_the_wfr_sample_by_starting_at_the_locked_start_date():
    """The WFR portfolios start in Sep 1964, so the pull must start at START_DATE (1960)."""
    from pull_CRSP_daily import START_DATE

    assert pd.Timestamp(START_DATE) == pd.Timestamp("1960-01-01")
    assert pd.Timestamp(START_DATE) < pd.Timestamp(config("PAPER_WFR_START"))
    assert pd.Timestamp(START_DATE) < pd.Timestamp(config("PAPER_ANOMALY_START"))


def test_years_without_rows_are_skipped_and_left_out_of_manifest(tmp_path, monkeypatch):
    import json

    import pull_CRSP_daily as module

    class FakeDb:
        def close(self):
            pass

    def fake_year(year, wrds_username=None, db=None):
        if year == 2025:  # past the end of the CRSP subscription
            return pd.DataFrame({"permno": [], "date": []})
        return pd.DataFrame({"permno": [1], "date": [pd.Timestamp(f"{year}-06-01")]})

    monkeypatch.setattr(module, "_connect", lambda username=None: FakeDb())
    monkeypatch.setattr(module, "pull_CRSP_daily_year", fake_year)
    years = pull_CRSP_daily("2024-01-01", "2025-12-31", data_dir=tmp_path)
    assert years == [2024]
    assert json.loads((tmp_path / "CRSP_daily_manifest.json").read_text())["years"] == [2024]
    assert not daily_year_path(2025, tmp_path).exists()


def test_daily_index_pull_uses_the_separate_2024_end_date(monkeypatch):
    import pull_CRSP_daily as module

    class FakeDb:
        def __init__(self):
            self.query = None

        def raw_sql(self, query, date_cols=None):
            self.query = query
            return pd.DataFrame({"date": [pd.Timestamp("2024-12-31")]})

        def close(self):
            pass

    db = FakeDb()
    monkeypatch.setattr(module, "_connect", lambda username=None: db)

    result = pull_CRSP_daily_index()

    assert result["date"].iloc[0] == pd.Timestamp("2024-12-31")
    assert "AND '2024-12-31'" in db.query
    assert "AND '2025-12-31'" not in db.query
