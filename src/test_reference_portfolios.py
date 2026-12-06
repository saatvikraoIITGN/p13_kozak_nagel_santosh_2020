"""Tests for loading the authors' daily anomaly portfolio benchmark."""

import pandas as pd
import pytest

from reference_portfolios import load_author_anomaly_portfolios

PORTFOLIO_COLUMNS = [f"r_anomaly_{index:02}" for index in range(50)]


def write_portfolio_csv(path, row_count=8, missing_rows=()):
    """Create a small CSV with the source file's column layout."""
    data = []
    for row_index in range(row_count):
        row = {
            "date": f"01/{row_index + 1:02}/2000",
            "rme": row_index / 100,
            "re_ew": row_index / 200,
        }
        row.update(
            {
                column: row_index / (100 + index)
                for index, column in enumerate(PORTFOLIO_COLUMNS)
            }
        )
        if row_index in missing_rows:
            row[PORTFOLIO_COLUMNS[0]] = None
        data.append(row)

    pd.DataFrame(data).to_csv(path, index=False)


def test_loader_drops_incomplete_days_and_returns_50_anomaly_series(tmp_path):
    path = tmp_path / "managed_portfolios_anom_d_50.csv"
    write_portfolio_csv(path, missing_rows=(0,))

    result = load_author_anomaly_portfolios(path)

    assert len(result) == 7
    assert result.columns.tolist() == ["date", "rme", *PORTFOLIO_COLUMNS]
    assert result["date"].iloc[0] == pd.Timestamp("2000-01-02")
    assert result["rme"].iloc[0] == pytest.approx(0.01)


def test_loader_rejects_input_with_more_than_25_percent_incomplete_days(tmp_path):
    path = tmp_path / "managed_portfolios_anom_d_50.csv"
    write_portfolio_csv(path, missing_rows=(0, 1))

    with pytest.raises(ValueError, match="More than 25%"):
        load_author_anomaly_portfolios(path)


def test_loader_preserves_missing_market_return(tmp_path):
    path = tmp_path / "managed_portfolios_anom_d_50.csv"
    write_portfolio_csv(path)
    data = pd.read_csv(path)
    data.loc[0, "rme"] = None
    data.to_csv(path, index=False)

    result = load_author_anomaly_portfolios(path)

    assert len(result) == 8
    assert pd.isna(result.loc[0, "rme"])


def test_loader_rejects_wrong_number_of_anomaly_portfolios(tmp_path):
    path = tmp_path / "managed_portfolios_anom_d_50.csv"
    write_portfolio_csv(path)
    data = pd.read_csv(path).drop(columns=PORTFOLIO_COLUMNS[-1])
    data.to_csv(path, index=False)

    with pytest.raises(ValueError, match="Expected 50 anomaly portfolios"):
        load_author_anomaly_portfolios(path)
