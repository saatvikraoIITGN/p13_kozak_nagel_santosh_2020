"""Tests for the walk-forward engine, including that nothing from the future is used."""

import dataclasses
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import walk_forward as wf
from extension_spec import EXTENSION

SPEC = dataclasses.replace(EXTENSION, baseline_train_end=datetime(2004, 12, 31), reestimation_months=3)


def world(seed=0, n_assets=6, end="2007-12-31"):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2001-01-02", end, name="date")
    loadings = rng.normal(size=(n_assets, n_assets)) * np.linspace(1, 0.2, n_assets)
    sigma = loadings @ loadings.T * 1e-5 + np.eye(n_assets) * 1e-6
    returns = 0.0002 + rng.normal(size=(len(dates), n_assets)) @ np.linalg.cholesky(sigma).T
    table = pd.DataFrame(returns, index=dates, columns=[f"r_a{i}" for i in range(n_assets)])
    table.insert(0, "rme", rng.normal(0.0003, 0.01, len(dates)))
    return table


def test_blocks_start_in_the_first_month_after_the_baseline_and_are_calendar_aligned():
    table = world()
    starts = wf.block_starts(table.index, SPEC.baseline_train_end, 3)
    assert starts[0] == pd.Timestamp("2005-01-03")
    assert [s.month for s in starts[:4]] == [1, 4, 7, 10]
    assert all(s > pd.Timestamp(SPEC.baseline_train_end) for s in starts)


def test_every_out_of_sample_day_is_scored_once_and_the_first_block_has_equal_kappas():
    table = world()
    result = wf.walk_forward(table, SPEC)
    expected = table.index[table.index > pd.Timestamp(SPEC.baseline_train_end)]
    assert result.oos_returns.index.equals(expected)
    assert result.oos_residuals.index.equals(expected)
    first = result.path.iloc[0]
    assert first["rolling_kappa"] == pytest.approx(first["fixed_kappa_kappa"])
    assert first["rolling_gamma"] == pytest.approx(first["fixed_kappa_gamma"])
    assert first["rolling_gamma"] == pytest.approx(first["fixed_gamma_gamma"])
    assert (result.path["fixed_kappa_kappa"] == first["fixed_kappa_kappa"]).all()
    assert (result.path["fixed_gamma_gamma"] == first["fixed_gamma_gamma"]).all()
    assert result.path["n_train"].is_monotonic_increasing  # expanding window


def test_no_look_ahead_changing_the_future_does_not_change_earlier_output():
    table = world()
    cut = pd.Timestamp("2006-07-03")
    altered = table.copy()
    rng = np.random.default_rng(99)
    future = altered.index >= cut
    altered.loc[future] = altered.loc[future] + rng.normal(0, 0.02, altered.loc[future].shape)
    base, other = wf.walk_forward(table, SPEC), wf.walk_forward(altered, SPEC)
    before = base.oos_returns.index < cut
    pd.testing.assert_frame_equal(base.oos_returns[before], other.oos_returns[other.oos_returns.index < cut])
    pd.testing.assert_frame_equal(base.oos_residuals[before], other.oos_residuals[other.oos_residuals.index < cut])
    earlier = base.path.index <= cut
    pd.testing.assert_frame_equal(base.path[earlier], other.path[other.path.index <= cut])


def test_no_look_ahead_truncating_the_sample_gives_the_same_earlier_output():
    table = world()
    cut = pd.Timestamp("2006-12-29")
    full = wf.walk_forward(table, SPEC)
    short = wf.walk_forward(table.loc[:cut], SPEC)
    # The last block of the short run is cut early, so compare only blocks that end before the cut.
    complete = short.path.index[:-1]
    pd.testing.assert_frame_equal(full.path.loc[complete], short.path.loc[complete])
    days = short.oos_returns.index[short.oos_returns.index < short.path.index[-1]]
    pd.testing.assert_frame_equal(full.oos_returns.loc[days], short.oos_returns.loc[days])


def test_training_window_ends_before_each_block_and_rolling_window_has_fixed_length():
    table = world()
    result = wf.walk_forward(table, SPEC)
    for start, row in result.path.iterrows():
        assert row["n_train"] == (table.index < start).sum()
    spec = dataclasses.replace(SPEC, window_type="rolling", rolling_window_months=12)
    rolled = wf.walk_forward(table, spec, arms=("rolling",))
    for start, row in rolled.path.iterrows():
        window = (table.index < start) & (table.index >= start - pd.DateOffset(months=12))
        assert row["n_train"] == window.sum()


def test_oos_return_uses_training_betas_and_coefficients_only_for_the_first_block():
    table = world()
    result = wf.walk_forward(table, SPEC, arms=("fixed_kappa",))
    train = table.index <= pd.Timestamp(SPEC.baseline_train_end)
    names = [c for c in table.columns if c.startswith("r_")]
    b, betas, _, _ = wf._fit(table.loc[train, names].to_numpy(), table.loc[train, "rme"].to_numpy(), ("cv",), 252)
    start = result.path.index[0]
    end = result.path.index[1]
    block = table[(table.index >= start) & (table.index < end)]
    expected = (block[names].to_numpy() - np.outer(block["rme"].to_numpy(), betas)) @ b
    assert np.allclose(result.oos_returns.loc[block.index, "fixed_kappa"], expected)


def test_bad_inputs_are_rejected():
    table = world()
    with pytest.raises(ValueError, match="Unknown arms"):
        wf.walk_forward(table, SPEC, arms=("nope",))
    with pytest.raises(ValueError, match="No dates after"):
        wf.block_starts(table.index, "2030-01-01", 1)
    with pytest.raises(ValueError, match="Unknown window"):
        wf.walk_forward(table, dataclasses.replace(SPEC, window_type="weird"))


def test_baseline_fit_equals_the_validated_estimator():
    import scs_estimator as se
    table = world()
    names = [c for c in table.columns if c.startswith("r_")]
    train = table.loc[: SPEC.baseline_train_end]
    returns, market = train[names].to_numpy(), train["rme"].to_numpy()
    b, _, kappa, gamma = wf._fit(returns, market, ("cv",), 252)
    estimate = se.estimate_l2(returns, market, names)
    assert kappa == estimate.kappa and gamma == pytest.approx(estimate.penalty)
    reference = estimate.coefficients.set_index("portfolio")["coefficient"].reindex(names).to_numpy()
    assert np.allclose(b, reference)


def test_fixed_gamma_rule_reports_the_implied_kappa():
    table = world()
    names = [c for c in table.columns if c.startswith("r_")]
    returns, market = table[names].to_numpy(), table["rme"].to_numpy()
    _, _, kappa, gamma = wf._fit(returns, market, ("cv",), 252)
    _, _, implied, same_gamma = wf._fit(returns, market, ("gamma", gamma), 252)
    assert same_gamma == gamma and implied == pytest.approx(kappa)


def test_empty_or_duplicate_arms_and_a_rolling_window_without_length_are_rejected():
    table = world()
    with pytest.raises(ValueError, match="non-empty"):
        wf.walk_forward(table, SPEC, arms=())
    with pytest.raises(ValueError, match="duplicates"):
        wf.walk_forward(table, SPEC, arms=("rolling", "rolling"))
    with pytest.raises(ValueError, match="rolling_window_months"):
        wf.walk_forward(table, dataclasses.replace(SPEC, window_type="rolling", rolling_window_months=None))


def test_a_training_window_that_reaches_into_the_test_block_fails_loudly(monkeypatch):
    """Runtime guard (#57): break the training mask on purpose and the engine must raise."""
    original = wf._training_rows

    def leaky(index, start, window_type, window_months):
        return original(index, start + pd.Timedelta(days=20), window_type, window_months)

    monkeypatch.setattr(wf, "_training_rows", leaky)
    with pytest.raises(RuntimeError, match="Look-ahead"):
        wf.walk_forward(world(), SPEC)
