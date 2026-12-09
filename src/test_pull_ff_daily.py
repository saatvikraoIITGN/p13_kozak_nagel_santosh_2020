"""Tests for the daily Fama-French pull that need no WRDS access."""

import pandas as pd

import pull_ff_daily as ff


def test_query_selects_the_factor_columns_from_the_requested_date():
    query = ff.build_query("1960-01-01")
    assert "FROM ff.factors_daily" in query and "date >= '1960-01-01'" in query
    assert all(c in query for c in ["mktrf", "smb", "hml", "rf", "umd"])


def test_load_returns_a_sorted_date_indexed_frame(tmp_path):
    frame = pd.DataFrame(
        {"date": pd.to_datetime(["2000-01-04", "2000-01-03"]), "mktrf": [0.01, -0.02], "smb": 0.0,
         "hml": 0.0, "rf": 0.0002, "umd": 0.0}
    )
    frame.to_parquet(tmp_path / "FF_factors_daily.parquet")
    out = ff.load_ff_daily(tmp_path)
    assert out.index.is_monotonic_increasing and out.index.name == "date"
    assert out.loc["2000-01-03", "mktrf"] == -0.02


def test_a_missing_username_does_not_raise(monkeypatch):
    monkeypatch.setattr(ff, "config", lambda *a, **k: (_ for _ in ()).throw(ValueError("not set")))
    assert ff._configured_username() == ""


def test_five_factor_query_selects_all_factors_and_momentum():
    query = ff.build_ff5_query("1963-07-01")
    assert "FROM ff.fivefactors_daily" in query and "date >= '1963-07-01'" in query
    assert all(c in query for c in ["mktrf", "smb", "hml", "rmw", "cma", "rf", "umd"])


def test_five_factor_loader_returns_a_sorted_date_indexed_frame(tmp_path):
    frame = pd.DataFrame(
        {"date": pd.to_datetime(["2000-01-04", "2000-01-03"]), "mktrf": [0.01, -0.02], "smb": 0.0, "hml": 0.0,
         "rmw": 0.001, "cma": -0.001, "rf": 0.0002, "umd": 0.0}
    )
    frame.to_parquet(tmp_path / "FF5_factors_daily.parquet")
    out = ff.load_ff5_daily(tmp_path)
    assert out.index.is_monotonic_increasing and out.loc["2000-01-03", "cma"] == -0.001
