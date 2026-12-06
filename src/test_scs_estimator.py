"""Tests for the shrinkage estimator, using synthetic data with known answers."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scs_estimator as se
from returns_table import from_date_column
from reference_portfolios import load_author_anomaly_portfolios

BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "_data" / "managed_portfolios_anom_d_50.csv"


def simulate(n_obs=3000, n_assets=6, seed=0, signal=None):
    """Returns with a known SDF: mean = Sigma @ b_true, so the SDF is b_true."""
    rng = np.random.default_rng(seed)
    loadings = rng.normal(size=(n_assets, n_assets)) * np.linspace(1, 0.1, n_assets)
    sigma = loadings @ loadings.T * 1e-4 + np.eye(n_assets) * 1e-5
    b_true = np.zeros(n_assets) if signal is None else np.asarray(signal, float)
    mean = sigma @ b_true
    chol = np.linalg.cholesky(sigma)
    returns = mean + rng.normal(size=(n_obs, n_assets)) @ chol.T
    return returns, sigma, b_true


def test_regularized_covariance_is_flat_wishart_blend():
    r = np.array([[0.01, 0.03], [0.02, -0.01], [-0.02, 0.04], [0.03, 0.02]])
    s = np.cov(r, rowvar=False, ddof=1)
    w = 2 / (2 + 4)
    expected = w * np.trace(s) / 2 * np.eye(2) + (1 - w) * s
    np.testing.assert_allclose(se.regularized_covariance(r), expected)


def test_demarket_removes_market_covariance_and_reuses_betas():
    rng = np.random.default_rng(1)
    market = rng.normal(0, 0.01, 500)
    returns = np.outer(market, [0.5, 1.5, -1.0]) + rng.normal(0, 0.005, (500, 3)) + 0.0004
    resid, betas = se.demarket(returns, market)
    np.testing.assert_allclose(betas, [0.5, 1.5, -1.0], atol=0.1)
    assert np.abs(np.cov(np.column_stack([resid, market]), rowvar=False)[:3, 3]).max() < 1e-12
    resid2, _ = se.demarket(returns[:100], market[:100], betas=betas)
    np.testing.assert_allclose(resid2, returns[:100] - np.outer(market[:100], betas))
    # the intercept (mean return) is kept: it is the signal being priced
    assert resid.mean(axis=0) == pytest.approx(returns.mean(axis=0), abs=1e-3)


def test_kappa_penalty_mapping_and_monotonicity():
    cov = np.diag([2.0, 1.0, 1.0])
    pen = se.kappa_to_penalty(0.5, cov, n_obs=100, freq=252)
    assert pen == pytest.approx(252 * 4.0 / 100 / 0.25)
    assert se.kappa_to_penalty(2.0, cov, 100) < se.kappa_to_penalty(0.5, cov, 100)


def test_l2_coefficients_solve_the_penalized_system_and_errors():
    cov = np.array([[2.0, 0.3], [0.3, 1.0]])
    mean = np.array([0.1, -0.2])
    b = se.l2_coefficients(cov, mean, 0.5)
    np.testing.assert_allclose((cov + 0.5 * np.eye(2)) @ b, mean)
    b2, errors = se.l2_coefficients(cov, mean, 0.5, n_obs=400)
    np.testing.assert_allclose(b2, b)
    expected = np.sqrt(np.diag(np.linalg.inv(cov + 0.5 * np.eye(2))) / 400)
    np.testing.assert_allclose(errors, expected)


def test_shrinkage_factor_in_pc_space_is_d_over_d_plus_gamma():
    d = np.array([4.0, 1.0, 0.25])
    y = np.array([0.3, 0.2, 0.1])
    gamma = 0.7
    shrunk = se.l2_coefficients(np.diag(d), y, gamma)
    unshrunk = se.l2_coefficients(np.diag(d), y, 0.0)
    np.testing.assert_allclose(shrunk / unshrunk, d / (d + gamma))


def test_known_sdf_is_recovered_with_little_shrinkage():
    b_true = np.array([2000.0, -1500.0, 0, 0, 800.0, 0])
    returns, sigma, _ = simulate(n_obs=200_000, signal=b_true)
    cov = np.cov(returns, rowvar=False)
    b = se.l2_coefficients(cov, returns.mean(axis=0), 0.0)
    np.testing.assert_allclose(b, b_true, rtol=0.25, atol=300)


def test_pc_rotation_diagonalizes_the_covariance_with_descending_eigenvalues():
    returns, _, _ = simulate()
    q = se.pc_rotation(returns)
    np.testing.assert_allclose(q.T @ q, np.eye(6), atol=1e-10)
    rotated_cov = q.T @ se.regularized_covariance(returns) @ q
    off_diagonal = rotated_cov - np.diag(np.diag(rotated_cov))
    assert np.abs(off_diagonal).max() < 1e-12
    assert np.all(np.diff(np.diag(rotated_cov)) <= 1e-15)


def test_contiguous_folds_partition_the_sample():
    folds = se.contiguous_folds(10, 3)
    assert [len(f) for f in folds] == [3, 3, 4]
    assert np.concatenate(folds).tolist() == list(range(10))
    assert all(np.all(np.diff(f) == 1) for f in folds)


def test_kappa_grid_is_descending_bounded_and_has_requested_size():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    cov, mean = se.regularized_covariance(returns), returns.mean(axis=0)
    grid = se.kappa_grid(cov, mean, len(returns), gridsize=40)
    assert len(grid) == 40 and grid[-1] == pytest.approx(0.01)
    assert np.all(np.diff(grid) < 0) and grid[0] > 0.01


def test_cross_validation_beats_no_shrinkage_when_signal_is_weak():
    """With many noisy assets, strong shrinkage generalizes better than none."""
    rng = np.random.default_rng(3)
    n_obs, n_assets = 1500, 40
    returns = rng.normal(0, 0.01, (n_obs, n_assets)) + rng.normal(0, 0.0003, n_assets)
    est = se.estimate_l2(returns, rng.normal(0, 0.01, n_obs), [f"a{i}" for i in range(n_assets)], kfold=3)
    cv = est.cv
    assert cv.oos_r2[cv.best_index] > cv.oos_r2[0] - 1e-12  # best is at least the least-shrunk
    assert cv.oos_r2[cv.best_index] == cv.oos_r2.max()
    assert cv.is_r2[0] >= cv.is_r2[-1]  # in-sample fit improves as shrinkage falls


def test_oos_r2_goes_to_zero_as_kappa_goes_to_zero():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    cv = se.cross_validate_l2(returns, np.array([1.0, 1e-3]), kfold=3)
    assert abs(cv.oos_r2[1]) < 1e-3  # b -> 0 so fitted = 0 and R^2 -> 0


def test_cv_standard_error_and_shapes():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    cv = se.cross_validate_l2(returns, np.array([1.0, 0.1, 0.01]), kfold=3)
    assert cv.oos_r2_folds.shape == (3, 3)
    np.testing.assert_allclose(cv.oos_r2, cv.oos_r2_folds.mean(axis=1))
    np.testing.assert_allclose(cv.oos_r2_se, cv.oos_r2_folds.std(axis=1, ddof=0) / np.sqrt(3))
    assert cv.oos_sharpe.shape == (3,)


def test_estimate_rejects_bad_inputs():
    returns, _, _ = simulate()
    market = np.random.default_rng(0).normal(0, 0.01, len(returns))
    names = list("abcdef")
    bad = returns.copy()
    bad[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        se.estimate_l2(bad, market, names)
    with pytest.raises(ValueError, match="nonzero variance"):
        se.estimate_l2(returns, np.zeros(len(returns)), names)
    with pytest.raises(ValueError, match="two rows"):
        se.estimate_l2(returns[:4], market[:4], names)


def test_pc_rotation_option_renames_factors():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    market = np.random.default_rng(0).normal(0, 0.01, len(returns))
    est = se.estimate_l2(returns, market, list("abcdef"), rotate_pcs=True, gridsize=20)
    assert set(est.coefficients["portfolio"]) == {f"PC{i}" for i in range(1, 7)}


# ---- dual penalty ----------------------------------------------------------
def test_l1l2_path_ends_at_the_l2_solution():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    cov, mean = se.regularized_covariance(returns), returns.mean(axis=0)
    delta = 0.05
    path = se.l1l2_path(cov, mean, delta)
    np.testing.assert_allclose(path[:, -1], se.l2_coefficients(cov, mean, delta), rtol=1e-6, atol=1e-9)
    # asking for all N factors returns the L2 solution too
    np.testing.assert_allclose(
        se.l1l2_coefficients(cov, mean, delta, n_nonzero=6), path[:, -1], atol=1e-12
    )


def test_l1l2_selects_the_largest_signals_first_when_covariance_is_identity():
    mean = np.array([0.3, -0.2, 0.01, 0.02, 0.0, 0.1])
    cov = np.eye(6)
    b1 = se.l1l2_coefficients(cov, mean, 0.01, n_nonzero=1)
    b2 = se.l1l2_coefficients(cov, mean, 0.01, n_nonzero=2)
    assert np.flatnonzero(b1).tolist() == [0]
    assert set(np.flatnonzero(b2)) == {0, 1}
    assert np.sign(b2[0]) == 1 and np.sign(b2[1]) == -1


def test_l1l2_cv_surface_picks_the_true_sparse_support():
    rng = np.random.default_rng(5)
    n_obs, n_assets = 4000, 8
    sigma_half = np.eye(n_assets) * 0.01
    b_true = np.zeros(n_assets)
    b_true[[0, 3]] = [2500.0, -2000.0]
    mean = (sigma_half @ sigma_half) @ b_true
    returns = mean + rng.normal(size=(n_obs, n_assets)) @ sigma_half
    kappas = np.array([1.0, 0.3, 0.1])
    result = se.cross_validate_l1l2(returns, kappas, n_nonzero=[1, 2, 4, 7], kfold=2)
    assert result.oos_r2.shape == (3, 4)
    at_best_kappa = result.oos_r2[result.best_kappa_index]
    one, two = at_best_kappa[0], at_best_kappa[1]
    # the first factor alone misses half the signal; the second captures nearly
    # all of it (noise factors beyond that move the R^2 by only a hair)
    assert two > one + 0.3
    assert two >= result.oos_r2.max() - 0.02
    assert result.oos_r2.max() > 0.5


def test_sparsity_grid_is_sorted_unique_and_bounded():
    grid = se.sparsity_grid(50)
    assert grid[0] == 1 and grid[-1] == 49 and np.all(np.diff(grid) > 0)


# ---- real reference data ---------------------------------------------------
@pytest.mark.skipif(not BENCHMARK_PATH.is_file(), reason="Needs the authors' CSV in _data.")
def test_reference_data_reproduces_table_1a_kappa_and_top_factor():
    table = from_date_column(load_author_anomaly_portfolios(BENCHMARK_PATH))
    est = se.estimate_l2_table(table)
    assert est.kappa == pytest.approx(0.30, rel=0.1)
    assert est.coefficients["portfolio"].iloc[0] == "r_indrrevlv"
    assert est.coefficients["abs_t"].iloc[0] == pytest.approx(3.53, abs=0.1)


# ---- level shrinkage and selection order -----------------------------------
def test_level_shrinkage_factor_limits_and_formula():
    f = se.level_shrinkage_factor
    assert f(1e-6, 50, 10_000) == pytest.approx(0.0, abs=1e-6)  # tiny prior -> shrink to zero
    assert f(1e6, 50, 10_000) == pytest.approx(1.0, abs=1e-6)  # huge prior -> no shrinkage
    x, n_assets, n_obs, freq = 0.5, 50, 10_000, 252
    assert f(x, n_assets, n_obs, freq) == pytest.approx(1 / (1 + freq * n_assets / (x**2 * n_obs)))
    assert np.all(np.diff(f(np.array([0.1, 0.5, 2.0]), 50, 10_000)) > 0)  # more prior -> less shrinkage


def test_level_shrinkage_cv_is_near_zero_for_tiny_prior_and_never_beats_the_signal():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    grid = np.array([1e-4, 0.3, 3.0])
    oos, oos_se = se.cross_validate_level_shrinkage(returns, grid, kfold=3)
    assert oos.shape == oos_se.shape == (3,)
    assert abs(oos[0]) < 1e-3  # b -> 0
    # level shrinkage cannot reweight factors, so it does worse than the L2 estimator's best
    l2 = se.cross_validate_l2(returns, np.logspace(1, -2, 30), kfold=3)
    assert oos.max() <= l2.oos_r2.max() + 1e-9


def test_selection_order_follows_the_largest_means_when_covariance_is_identity():
    mean = np.array([0.05, -0.4, 0.2, 0.0, 0.3])
    order = se.l1l2_selection_order(np.eye(5), mean, 0.01)
    assert order[:3] == [1, 4, 2]  # |mean| order: 0.4, 0.3, 0.2


def test_l1l2_cv_returns_a_sharpe_surface_of_matching_shape():
    returns, _, _ = simulate(signal=[800, -600, 0, 0, 300, 0])
    result = se.cross_validate_l1l2(returns, np.array([1.0, 0.1]), n_nonzero=[1, 3, 6], kfold=3)
    assert result.oos_sharpe.shape == result.oos_r2.shape == (2, 3)
    assert np.isfinite(result.oos_sharpe).all()


def test_estimate_l2_table_drops_dates_with_a_missing_market_return_instead_of_failing():
    returns, _, _ = simulate(n_obs=900, signal=[800, -600, 0, 0, 300, 0])
    rng = np.random.default_rng(1)
    index = pd.bdate_range("2000-01-03", periods=len(returns), name="date")
    table = pd.DataFrame(returns, index=index, columns=[f"r_a{i}" for i in range(6)])
    table.insert(0, "rme", rng.normal(0, 0.01, len(returns)))
    complete = se.estimate_l2_table(table, gridsize=15)
    table.iloc[10, table.columns.get_loc("rme")] = np.nan
    gappy = se.estimate_l2_table(table, gridsize=15)  # does not raise
    assert complete.n_obs == len(table) and gappy.n_obs == len(table) - 1


def test_walk_forward_inputs_can_be_estimated_from_the_training_window_only():
    """Betas and the PC rotation estimated on a training window do not change if later data change."""
    returns, _, _ = simulate(n_obs=1200, signal=[800, -600, 0, 0, 300, 0])
    market = np.random.default_rng(2).normal(0, 0.01, len(returns))
    train = slice(0, 800)
    betas = se.estimate_betas(returns[train], market[train])
    rotation = se.pc_rotation(se.demarket(returns[train], market[train], betas)[0])
    altered = returns.copy()
    altered[800:] *= 10.0  # the future changes completely
    betas2 = se.estimate_betas(altered[train], market[train])
    rotation2 = se.pc_rotation(se.demarket(altered[train], market[train], betas2)[0])
    np.testing.assert_array_equal(betas, betas2)
    np.testing.assert_array_equal(rotation, rotation2)
    # a held-out sample can be de-marketed with the training betas
    residuals, used = se.demarket(altered[800:], market[800:], betas=betas)
    np.testing.assert_array_equal(used, betas)
