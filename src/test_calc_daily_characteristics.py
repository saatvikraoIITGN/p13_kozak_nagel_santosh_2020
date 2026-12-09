
"""Tests for daily regression-based anomaly characteristics.

Synthetic returns with known statistical properties are used to
validate regression estimates, minimum observation requirements,
formation-month timing and missing market index coverage.
"""

import numpy as np
import pandas as pd

from calc_daily_characteristics import ivol, beta, daily_characteristics


def test_ivol():
    """Recover the standard deviation of known regression residuals."""
    rng = np.random.default_rng(123)

    X = rng.normal(0, 0.01, size=(60, 3))
    design = np.column_stack([np.ones(60), X])

    noise = rng.normal(0, 0.02, size=60)

    # Remove the component of noise explained by the factors.
    coefficients = np.linalg.lstsq(design, noise, rcond=None)[0]
    residuals = noise - design @ coefficients

    stock = pd.DataFrame(X, columns=["mktrf", "smb", "hml"])
    stock["rf"] = 0.0001
    stock["ret"] = (
        stock["rf"] + X @ np.array([1.2, 0.5, -0.3]) + residuals
    )

    expected = np.std(residuals, ddof=1)

    assert np.isclose(ivol(stock), expected)


def test_beta():
    """Recover a known market beta from synthetic daily returns."""
    rng = np.random.default_rng(123)
    dates = pd.bdate_range("2010-01-01", "2014-12-31")
    market = rng.normal(0, 0.01, len(dates))

    stock = pd.DataFrame({
        "date": dates,
        "ewretd": market,
        "ret": 0.0001 + 1.5 * market,
    })

    assert np.isclose(beta(stock), 1.5)


def test_ivol_insufficient_history():
    """Return NaN when fewer than 40 daily observations are available."""
    stock = pd.DataFrame({
        "ret": np.zeros(39),
        "rf": np.zeros(39),
        "mktrf": np.zeros(39),
        "smb": np.zeros(39),
        "hml": np.zeros(39),
    })

    assert np.isnan(ivol(stock))


def test_beta_insufficient_history():
    """Return NaN when fewer than 36 calendar months are available."""
    dates = pd.bdate_range("2010-01-01", "2011-12-31")

    stock = pd.DataFrame({
        "date": dates,
        "ret": np.zeros(len(dates)),
        "ewretd": np.zeros(len(dates)),
    })

    assert np.isnan(beta(stock))


def synthetic_data():
    """Generate reproducible daily stock, factor and market observations."""
    rng = np.random.default_rng(123)
    dates = pd.bdate_range("2010-01-01", "2015-12-31")
    n = len(dates)

    factors = pd.DataFrame({
        "date": dates,
        "mktrf": rng.normal(0, 0.01, n),
        "smb": rng.normal(0, 0.01, n),
        "hml": rng.normal(0, 0.01, n),
        "rf": np.full(n, 0.0001),
    })

    market = pd.DataFrame({
        "date": dates,
        "ewretd": rng.normal(0, 0.01, n),
    })

    daily = pd.DataFrame({
        "date": dates,
        "permno": 10001,
        "ret": rng.normal(0, 0.02, n),
    })

    return daily, factors, market


def test_no_lookahead():
    """Verify that future stock returns cannot affect past characteristics."""
    daily, factors, market = synthetic_data()
    month = pd.Timestamp("2014-12-31")

    original = daily_characteristics(
        daily, factors, market, [month]
    )

    modified = daily.copy()
    modified.loc[modified["date"] > month, "ret"] = 0.5

    updated = daily_characteristics(
        modified, factors, market, [month]
    )

    pd.testing.assert_frame_equal(original, updated)


def test_missing_market_coverage():
    """Prevent stale beta estimates beyond available market index coverage."""
    daily, factors, market = synthetic_data()

    market = market.loc[market["date"] <= "2014-12-31"]

    result = daily_characteristics(
        daily, factors, market, [pd.Timestamp("2015-01-31")]
    )

    assert result["betaarb"].isna().all()
    assert result["ivol"].notna().all()


def test_rolling_beta_matches_reference():
    """Verify that optimized rolling beta matches direct daily regression.

    Compare estimates across multiple formation months using identical
    60-month calendar windows and synthetic daily return observations.
    """
    from calc_daily_characteristics import (
        monthly_beta_statistics,
        rolling_beta,
    )

    daily, factors, market = synthetic_data()

    statistics = monthly_beta_statistics(daily, market)
    optimized = rolling_beta(statistics)

    months = pd.date_range(
        "2014-01-31", "2015-12-31", freq="ME"
    )

    reference = daily_characteristics(
        daily, factors, market, months
    )["betaarb"]

    np.testing.assert_allclose(
        optimized.reindex(reference.index).to_numpy(),
        reference.to_numpy(),
        rtol=1e-10,
        atol=1e-12,
    )


def test_rolling_ivol_matches_reference():
    """Verify optimized residual volatility against direct daily OLS."""
    from calc_daily_characteristics import (
        monthly_ivol_statistics,
        rolling_ivol,
    )

    daily, factors, market = synthetic_data()

    statistics = monthly_ivol_statistics(daily, factors)
    optimized = rolling_ivol(statistics)

    months = pd.date_range(
        "2014-01-31", "2015-12-31", freq="ME"
    )

    reference = daily_characteristics(
        daily, factors, market, months
    )["ivol"]

    np.testing.assert_allclose(
        optimized.reindex(reference.index).to_numpy(),
        reference.to_numpy(),
        rtol=1e-10,
        atol=1e-12,
    )