"""Tests for the Table 1(a) reference estimator."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reference_portfolios import load_author_anomaly_portfolios
from table_1a import (
    _regularized_covariance,
    compare_table_1a,
    estimate_table_1a,
)

BENCHMARK_PATH = (
    Path(__file__).resolve().parents[1] / "_data" / "managed_portfolios_anom_d_50.csv"
)


def test_regularized_covariance_uses_flat_wishart_target():
    returns = np.array(
        [
            [0.01, 0.03],
            [0.02, -0.01],
            [-0.02, 0.04],
            [0.03, 0.02],
        ]
    )
    sample_covariance = np.cov(returns, rowvar=False, ddof=1)
    shrinkage = 2 / (2 + len(returns))
    expected = (
        shrinkage * np.trace(sample_covariance) / 2 * np.eye(2)
        + (1 - shrinkage) * sample_covariance
    )

    np.testing.assert_allclose(_regularized_covariance(returns), expected)


def test_estimator_rejects_missing_market_returns():
    data = pd.DataFrame(
        {
            "date": pd.date_range("2000-01-01", periods=6),
            "rme": [0.01, 0.02, np.nan, 0.03, 0.01, -0.01],
            **{
                f"r_anomaly_{index:02}": np.arange(6, dtype=float) / (index + 1)
                for index in range(50)
            },
        }
    )

    with pytest.raises(ValueError, match="rme.*finite"):
        estimate_table_1a(data)


def test_estimator_runs_without_the_reference_csv():
    rng = np.random.default_rng(12345)
    n_observations = 120
    market = rng.normal(0.0003, 0.01, n_observations)
    loadings = rng.normal(0, 0.5, 50)
    means = np.linspace(-0.002, 0.002, 50)
    returns = (
        means + np.outer(market, loadings) + rng.normal(0, 0.02, (n_observations, 50))
    )
    data = pd.DataFrame(
        {
            "date": pd.date_range("2000-01-01", periods=n_observations),
            "rme": market,
            **{f"r_anomaly_{index:02}": returns[:, index] for index in range(50)},
        }
    )

    estimate = estimate_table_1a(data)

    assert estimate.n_observations == n_observations
    assert len(estimate.coefficients) == 50
    assert np.isfinite(estimate.coefficients[["coefficient", "abs_t"]]).all().all()
    assert estimate.coefficients["abs_t"].is_monotonic_decreasing
    assert estimate.kappa > 0


def test_author_benchmark_reproduces_table_1a_within_reference_tolerances():
    if not BENCHMARK_PATH.is_file():
        pytest.skip(
            "Download the public SCS benchmark CSV to run this integration test."
        )

    portfolios = load_author_anomaly_portfolios(BENCHMARK_PATH)
    estimate = estimate_table_1a(portfolios)
    comparison = compare_table_1a(estimate)

    assert estimate.n_observations == len(portfolios)
    assert comparison.passed
