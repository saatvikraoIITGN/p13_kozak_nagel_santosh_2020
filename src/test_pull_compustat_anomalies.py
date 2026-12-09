"""Tests for the Compustat and CRSP listing pulls that need no WRDS access."""

import pandas as pd
import pytest

import pull_CRSP_listing as listing
import pull_compustat_anomalies as comp


def test_column_lists_have_no_duplicates_and_cover_the_keys():
    for columns in (comp.ANNUAL_COLUMNS, comp.QUARTERLY_COLUMNS):
        assert len(columns) == len(set(columns))
        assert {"gvkey", "datadate"} <= set(columns)
    assert "rdq" in comp.QUARTERLY_COLUMNS  # report date for the one-month lag rule


def test_every_variable_the_authors_definitions_use_is_pulled():
    needed_annual = {
        "at", "act", "che", "lct", "dlc", "dltt", "txp", "dp", "mib", "pstk", "ceq", "ppegt", "invt",
        "capx", "ppent", "sale", "cogs", "ib", "seq", "rect", "aco", "intan", "ao", "ap", "lco", "lo",
        "dltis", "prstkc", "sstk", "dvt", "oancf", "gp",
    }
    assert needed_annual <= set(comp.ANNUAL_COLUMNS)
    assert {"ibq", "atq", "ceqq", "seqq"} <= set(comp.QUARTERLY_COLUMNS)


def test_queries_apply_the_standard_filters_and_start_date():
    for table, columns in (("funda", comp.ANNUAL_COLUMNS), ("fundq", comp.QUARTERLY_COLUMNS)):
        query = comp.build_query(table, columns)
        assert f"FROM comp.{table}" in query
        for clause in ("indfmt = 'INDL'", "datafmt = 'STD'", "popsrc = 'D'", "consol = 'C'", "datadate >= '1959-01-01'"):
            assert clause in query
        assert all(c in query for c in columns)


def test_split_adjusted_shares_removes_stock_splits():
    shares = pd.DataFrame({"shrout": [1000.0, 2000.0], "cfacshr": [2.0, 1.0]})
    # a 2-for-1 split doubles shrout but the cumulative factor halves relative to the earlier month
    out = listing.split_adjusted_shares(shares)
    assert out.tolist() == [2_000_000.0, 2_000_000.0]  # no issuance happened: unchanged


def test_age_counts_whole_months_since_the_first_listing():
    assert listing.age_in_months("1926-12-31", "1927-02-28") == 2
    assert listing.age_in_months("1999-06-30", "1999-06-30") == 0
    assert listing.age_in_months("1999-06-30", "2001-05-31") == 23


def test_a_missing_wrds_username_does_not_raise(monkeypatch):
    """Code that does not connect (tests, CI) must not need credentials."""
    monkeypatch.delenv("WRDS_USERNAME", raising=False)
    monkeypatch.setattr(comp, "config", lambda *a, **k: (_ for _ in ()).throw(ValueError("not set")))
    monkeypatch.setattr(listing, "config", lambda *a, **k: (_ for _ in ()).throw(ValueError("not set")))
    assert comp._configured_username() == "" and listing._configured_username() == ""
