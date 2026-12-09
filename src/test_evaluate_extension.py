"""Tests for the extension evaluation: metric formulas, win rule, bootstrap."""

import dataclasses
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import evaluate_extension as ev
import scs_estimator as se
import walk_forward as wf
from extension_spec import EXTENSION
from test_walk_forward import SPEC as WF_SPEC, world

SPEC = dataclasses.replace(
    WF_SPEC,
    covid_start=datetime(2006, 1, 1), covid_end=datetime(2006, 12, 31),
    comparison_windows={"pre_covid": (datetime(2005, 1, 1), datetime(2005, 12, 31)),
                        "post_covid": (datetime(2007, 1, 1), datetime(2007, 12, 31))},
)


def test_r2_equals_papers_formula_when_the_coefficients_are_constant():
    rng = np.random.default_rng(1)
    r = rng.normal(0.001, 0.01, (400, 5))
    b = rng.normal(size=5) * 50
    cov = np.cov(r, rowvar=False, ddof=0)
    assert ev.cross_sectional_r2(r, r @ b) == pytest.approx(se.cross_sectional_r2(cov @ b, r.mean(axis=0)))


def test_perfect_fit_gives_r2_of_one_and_sharpe_matches_definition():
    rng = np.random.default_rng(2)
    r = rng.normal(0.001, 0.01, (300, 4))
    # fitted = cov(r, p) with p chosen so that cov @ b = mean exactly
    b = np.linalg.solve(np.cov(r, rowvar=False, ddof=0), r.mean(axis=0))
    assert ev.cross_sectional_r2(r, r @ b) == pytest.approx(1.0)
    p = r @ b
    assert ev.sharpe(p) == pytest.approx(np.sqrt(252) * p.mean() / p.std(ddof=1))


def test_evaluate_reports_every_window_and_arm_and_windows_are_disjoint_slices():
    result = wf.walk_forward(world(), WF_SPEC)
    metrics = ev.evaluate(result, SPEC)
    assert set(metrics["window"]) == {"covid", "pre_covid", "post_covid"}
    assert set(metrics["arm"]) == set(wf.ARMS)
    assert metrics.groupby("window")["n_days"].nunique().eq(1).all()
    assert metrics["oos_r2"].notna().all() and metrics["oos_sharpe"].notna().all()


def test_win_rule_needs_both_metrics():
    metrics = pd.DataFrame({
        "window": ["a", "a", "b", "b", "c", "c"],
        "arm": ["rolling", "fixed_kappa"] * 3,
        "oos_r2": [0.5, 0.4, 0.5, 0.4, 0.3, 0.4],
        "oos_sharpe": [1.0, 0.5, 0.2, 0.5, 0.2, 0.1],
    })
    out = ev.verdicts(metrics).set_index("window")["verdict"]
    assert out["a"] == "rolling better"
    assert out["b"] == "no clear improvement"  # higher R2 but lower Sharpe
    assert out["c"] == "no clear improvement"  # higher Sharpe but lower R2


def test_bootstrap_is_reproducible_and_identical_arms_have_zero_difference():
    result = wf.walk_forward(world(), WF_SPEC)
    a = ev.bootstrap_differences(result, "covid", SPEC, draws=50)
    b = ev.bootstrap_differences(result, "covid", SPEC, draws=50)
    assert a == b
    same = ev.bootstrap_differences(result, "covid", SPEC, candidate="fixed_kappa", reference="fixed_kappa", draws=20)
    assert same["r2_diff_p05"] == 0 and same["sharpe_diff_p95"] == 0


def test_empty_window_is_rejected():
    result = wf.walk_forward(world(), WF_SPEC)
    spec = dataclasses.replace(SPEC, covid_start=datetime(2030, 1, 1), covid_end=datetime(2030, 12, 31))
    with pytest.raises(ValueError, match="no out-of-sample days"):
        ev.evaluate(result, spec)


def test_default_windows_come_from_the_frozen_spec():
    assert list(ev.windows()) == ["covid", "pre_covid", "post_covid"]
    assert ev.windows()["covid"] == (EXTENSION.covid_start, EXTENSION.covid_end)


def test_bootstrap_works_on_windows_shorter_than_the_block_size():
    result = wf.walk_forward(world(), WF_SPEC)
    first_days = result.oos_returns.index[:15]  # fewer than the 21-day block
    spec = dataclasses.replace(SPEC, covid_start=first_days[0].to_pydatetime(), covid_end=first_days[-1].to_pydatetime())
    out = ev.bootstrap_differences(result, "covid", spec, draws=30)
    assert np.isfinite([out["r2_diff_p05"], out["sharpe_diff_p95"]]).all()
    assert 0 <= out["share_rolling_better_sharpe"] <= 1
    one_day = result.oos_returns.index[:1]
    short = dataclasses.replace(spec, covid_start=one_day[0].to_pydatetime(), covid_end=one_day[0].to_pydatetime())
    with pytest.raises(ValueError, match="no out-of-sample days"):
        ev.evaluate(result, short)
