"""Tests for the extension outputs, on the synthetic walk-forward world."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

import extension_outputs as eo
from test_evaluate_extension import SPEC as EVAL_SPEC
from test_walk_forward import world

SPEC = dataclasses.replace(EVAL_SPEC, n_portfolios=6)  # the synthetic world has 6 portfolios


def test_rescaling_uses_only_data_through_the_training_end():
    table = world()
    end = SPEC.baseline_train_end
    scaled = eo.rescale_through(table, end)
    before = scaled.index <= pd.Timestamp(end)
    names = [c for c in table if c.startswith("r_")]
    # every portfolio has the market's volatility over the training window
    np.testing.assert_allclose(scaled.loc[before, names].std(), scaled.loc[before, "rme"].std())
    # changing data after the training end does not change the scale factors
    altered = table.copy()
    altered.loc[~before, names] *= 7.0
    ratio_base = scaled[names] / table[names]
    ratio_altered = eo.rescale_through(altered, end)[names] / altered[names]
    np.testing.assert_allclose(ratio_base.iloc[0], ratio_altered.iloc[0])
    assert (scaled["rme"] == table["rme"]).all()


def test_rescaling_rejects_a_portfolio_without_variation():
    table = world()
    table["r_a0"] = 0.0
    with pytest.raises(ValueError, match="no variation"):
        eo.rescale_through(table, SPEC.baseline_train_end)


def test_outputs_are_written_with_generated_captions_and_text(tmp_path):
    metrics, verdicts, _, path, summary = eo.build_extension_outputs(world(), tmp_path, SPEC)
    for name in ("extension_metrics.tex", "extension_metrics.parquet", "extension_kappa_path.png",
                 "extension_kappa_path.html", "extension_kappa_path.parquet", "extension_summary.txt"):
        assert (tmp_path / name).is_file(), name
    tex = (tmp_path / "extension_metrics.tex").read_text()
    assert "\\begin{tabular}" in tex and "\\label{tab:extension}" in tex
    # one row per (window, arm) in the table body
    body = tex.split("\\midrule")[1].split("\\bottomrule")[0]
    assert body.count("\\\\") == len(metrics)
    # the caption states the COVID-window difference that is in the verdicts
    covid = verdicts[(verdicts["window"] == "covid") & (verdicts["reference"] == "fixed_kappa")].iloc[0]
    assert f"{abs(covid['r2_diff']):.3f}" in tex
    assert f"{covid['r2_diff']:+.3f}" in summary and str(len(path)) in summary
    assert (tmp_path / "extension_summary.txt").read_text().strip() == summary


def test_caption_names_the_windows_the_rolling_arm_wins():
    metrics = pd.DataFrame(
        [{"window": w, "arm": a, "n_days": 10, "oos_r2": r2, "oos_sharpe": sr}
         for w in ("covid", "pre_covid", "post_covid")
         for a, r2, sr in (("rolling", 0.3, 1.0), ("fixed_kappa", 0.2, 0.5), ("fixed_gamma", 0.2, 0.5))]
    )
    import evaluate_extension as ev

    verdicts = pd.concat([ev.verdicts(metrics, reference="fixed_kappa"), ev.verdicts(metrics, reference="fixed_gamma")])
    bootstrap = pd.DataFrame(
        [{"window": w, "r2_diff_p05": -0.1, "r2_diff_p95": 0.2, "sharpe_diff_p05": -0.1, "sharpe_diff_p95": 0.3}
         for w in ("covid", "pre_covid", "post_covid")]
    )
    tex = eo.metrics_tex(metrics, verdicts, bootstrap, SPEC)
    assert "the rolling arm wins the COVID-19 window, the Pre-COVID window, the Post-COVID window" in tex
    assert "higher by 0.10" in tex


def test_a_table_with_the_wrong_number_of_portfolios_is_rejected():
    with pytest.raises(ValueError, match="Expected 50 portfolios, found 6"):
        eo.check_inputs(world(), dataclasses.replace(SPEC, n_portfolios=50))


def test_missing_returns_are_an_error_not_silently_dropped():
    table = world()
    table.iloc[[10, 11], 2] = np.nan
    table.iloc[300, 0] = np.nan  # the market return too
    with pytest.raises(ValueError, match="3 missing returns on 3 dates"):
        eo.check_inputs(table, SPEC)
    with pytest.raises(ValueError, match="missing returns"):
        eo.run_extension(table, SPEC)


def test_a_portfolio_without_coverage_in_a_year_is_named_in_the_outputs(tmp_path):
    table = world()
    table.loc["2007-01-01":, "r_a3"] = 0.0  # characteristic not computable in the last year
    assert eo.coverage_gaps(table, SPEC) == {"a3": [("2007-01", "2007-12")]}
    _, _, _, _, summary = eo.build_extension_outputs(table, tmp_path, SPEC)
    assert "a3 (2007-01 to 2007-12)" in summary
    assert "a3 (2007-01 to 2007-12)" in (tmp_path / "extension_metrics.tex").read_text()
    assert eo.coverage_gaps(world(), SPEC) == {}


def test_a_gap_that_starts_partway_through_a_year_is_caught():
    """betaarb in 2025: returns in January, flat from February (Lena's case on #71)."""
    table = world()
    table.loc["2007-02-01":, "r_a3"] = 0.0
    assert table.loc["2007", "r_a3"].std() > 0  # a year-level check would miss it
    assert eo.coverage_gaps(table, SPEC) == {"a3": [("2007-02", "2007-12")]}


def test_separate_gaps_are_reported_as_separate_ranges():
    table = world()
    table.loc["2006-03-01":"2006-04-30", "r_a1"] = 0.0
    table.loc["2007-06-01":"2007-06-30", "r_a1"] = 0.0
    gaps = eo.coverage_gaps(table, SPEC)
    assert gaps == {"a1": [("2006-03", "2006-04"), ("2007-06", "2007-06")]}
    assert eo._gap_text(gaps).endswith("a1 (2006-03 to 2006-04, 2007-06).")


def test_the_sensitivity_set_is_the_35_anomalies_built_before_the_switch():
    assert len(eo.SENSITIVITY_35) == 35 and len(set(eo.SENSITIVITY_35)) == 35
    assert {"mom12", "value", "strev", "noa"} <= set(eo.SENSITIVITY_35)
    assert not {"sue", "betaarb", "shortint", "indmom"} & set(eo.SENSITIVITY_35)  # built later


def test_subset_keeps_the_market_and_rejects_missing_portfolios():
    table = world()
    sub = eo.subset_table(table, ["a0", "a2"])
    assert list(sub.columns) == ["rme", "r_a0", "r_a2"]
    with pytest.raises(ValueError, match="lacks 1 of the requested portfolios"):
        eo.subset_table(table, ["a0", "zz"])


def test_sensitivity_run_writes_its_own_labelled_table(tmp_path):
    metrics, _, _ = eo.build_sensitivity_35(world(), tmp_path, SPEC, anomalies=("a0", "a1", "a2", "a3"))
    tex = (tmp_path / "extension_metrics_35.tex").read_text()
    assert "\\label{tab:extension_35}" in tex and "Sensitivity check on the 4 anomalies" in tex
    assert "issue \\#61" in tex
    assert set(metrics["arm"]) == {"rolling", "fixed_kappa", "fixed_gamma"}
    assert (tmp_path / "extension_metrics_35.parquet").is_file()
