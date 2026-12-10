"""Tests that analysis constants in settings.py cannot be overridden.

The rubric requires START_DATE and END_DATE to be committed constants so that
two people with different .env files building the same commit get identical
output. These tests guard against reintroducing an environment override.
"""

from datetime import datetime

import settings


def test_locked_constants_ignore_environment(monkeypatch):
    """An environment variable must not change a locked constant."""
    monkeypatch.setenv("START_DATE", "1999-01-01")
    monkeypatch.setenv("END_DATE", "1999-12-31")
    monkeypatch.setenv("CRSP_INDEX_END_DATE", "1999-12-31")
    assert settings.config("START_DATE") == settings.START_DATE
    assert settings.config("END_DATE") == settings.END_DATE
    assert settings.config("CRSP_INDEX_END_DATE") == settings.CRSP_INDEX_END_DATE


def test_locked_constants_ignore_cli():
    """A command-line flag must not change a locked constant."""
    cli = {
        "START_DATE": "1999-01-01",
        "END_DATE": "1999-12-31",
        "CRSP_INDEX_END_DATE": "1999-12-31",
    }
    assert settings.config("START_DATE", cli_vars=cli) == settings.START_DATE
    assert settings.config("END_DATE", cli_vars=cli) == settings.END_DATE
    assert settings.config("CRSP_INDEX_END_DATE", cli_vars=cli) == settings.CRSP_INDEX_END_DATE


def test_paper_sample_ordering():
    """Paper sample boundaries must be internally consistent."""
    assert settings.START_DATE <= settings.PAPER_WFR_START
    assert settings.PAPER_WFR_START < settings.PAPER_ANOMALY_START
    assert settings.PAPER_ANOMALY_START < settings.PAPER_TRAIN_END
    assert settings.PAPER_TRAIN_END < settings.PAPER_END <= settings.END_DATE
    assert settings.PAPER_TRAIN_END == datetime(2004, 12, 31)


def test_crsp_index_end_precedes_the_project_end():
    assert settings.CRSP_INDEX_END_DATE == datetime(2024, 12, 31)
    assert settings.CRSP_INDEX_END_DATE < settings.END_DATE


def test_a_default_is_returned_for_an_unset_variable(monkeypatch):
    """config(name, default=...) returns the default instead of raising."""
    monkeypatch.delenv("P13_UNSET_VARIABLE", raising=False)
    assert settings.config("P13_UNSET_VARIABLE", default="fallback", cli_vars={}) == "fallback"
    assert settings.config("P13_UNSET_VARIABLE", default="7", cast=int, cli_vars={}) == 7


def test_an_unset_variable_without_a_default_raises_a_clear_error(monkeypatch):
    import pytest

    monkeypatch.delenv("P13_UNSET_VARIABLE", raising=False)
    with pytest.raises(ValueError, match="P13_UNSET_VARIABLE.*is not defined"):
        settings.config("P13_UNSET_VARIABLE", cli_vars={})


def test_wrds_pull_modules_import_without_a_wrds_username(monkeypatch):
    """A clean clone without .env can import the pull modules (tests, doit list)."""
    import importlib

    monkeypatch.delenv("WRDS_USERNAME", raising=False)
    for name in ("pull_CRSP_stock", "pull_CRSP_Compustat"):
        importlib.reload(importlib.import_module(name))
