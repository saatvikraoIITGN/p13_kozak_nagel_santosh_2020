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
    assert settings.config("START_DATE") == settings.START_DATE
    assert settings.config("END_DATE") == settings.END_DATE


def test_locked_constants_ignore_cli():
    """A command-line flag must not change a locked constant."""
    cli = {"START_DATE": "1999-01-01", "END_DATE": "1999-12-31"}
    assert settings.config("START_DATE", cli_vars=cli) == settings.START_DATE
    assert settings.config("END_DATE", cli_vars=cli) == settings.END_DATE


def test_paper_sample_ordering():
    """Paper sample boundaries must be internally consistent."""
    assert settings.START_DATE <= settings.PAPER_WFR_START
    assert settings.PAPER_WFR_START < settings.PAPER_ANOMALY_START
    assert settings.PAPER_ANOMALY_START < settings.PAPER_TRAIN_END
    assert settings.PAPER_TRAIN_END < settings.PAPER_END <= settings.END_DATE
    assert settings.PAPER_TRAIN_END == datetime(2004, 12, 31)
