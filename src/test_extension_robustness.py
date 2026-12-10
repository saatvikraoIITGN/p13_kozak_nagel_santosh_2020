"""Tests for the robustness variants, on the synthetic walk-forward world."""

import dataclasses

import pandas as pd
import pytest

import extension_robustness as er
from test_extension_outputs import SPEC
from test_walk_forward import world

NAMES = [f"a{i}" for i in range(6)]


def validation(correlations):
    return pd.DataFrame({"correlation": correlations}, index=NAMES)


def test_well_matched_applies_the_pre_registered_threshold_inclusively():
    v = validation([0.99, 0.80, 0.79, 0.13, 0.95, 0.6])
    assert er.well_matched(v) == ["a0", "a1", "a4"]


@pytest.mark.parametrize(
    "name, change",
    [
        ("window_5y", {"window_type": "rolling", "rolling_window_months": 60}),
        ("window_10y", {"window_type": "rolling", "rolling_window_months": 120}),
        ("reestimate_quarterly", {"reestimation_months": 3}),
        ("reestimate_annual", {"reestimation_months": 12}),
        ("baseline", {}),
        ("well_matched_only", {}),
    ],
)
def test_every_variant_spec_changes_only_the_named_parameters(name, change):
    expected = dataclasses.asdict(SPEC) | change
    assert dataclasses.asdict(er.variant_spec(name, SPEC)) == expected


def test_unknown_variant_is_rejected():
    with pytest.raises(ValueError, match="Unknown variant"):
        er.variant_spec("nope", SPEC)


def test_run_variants_reports_every_variant_window_and_reference_and_baseline_matches_main_run():
    import extension_outputs as eo
    table = world()
    v = validation([0.99, 0.95, 0.9, 0.5, 0.85, 0.82])
    results = er.run_variants(table, v, SPEC)
    assert set(results["variant"]) == set(er.VARIANT_NAMES)
    assert set(results["reference"]) == {"fixed_kappa", "fixed_gamma"}
    assert results.groupby("variant")["window"].nunique().eq(3).all()
    assert results.loc[results["variant"] == "well_matched_only", "n_portfolios"].eq(5).all()
    _, metrics, verdicts, _ = eo.run_extension(table, SPEC)
    for reference in ("fixed_kappa", "fixed_gamma"):
        base = results[(results["variant"] == "baseline") & (results["reference"] == reference)].set_index("window")
        main = verdicts[verdicts["reference"] == reference].set_index("window")
        assert base["r2_diff"].round(12).equals(main["r2_diff"].round(12)), reference
        assert base["sharpe_diff"].round(12).equals(main["sharpe_diff"].round(12)), reference
        assert (base["rolling_better"] == main["verdict"].str.endswith("better")).all(), reference
    # every variant has all three windows against both references
    counts = results.groupby(["variant", "reference"])["window"].nunique()
    assert len(counts) == len(er.VARIANT_NAMES) * 2 and (counts == 3).all()


def test_well_matched_variant_needs_the_validation_table():
    with pytest.raises(ValueError, match="validation table"):
        er.run_variants(world(), None, SPEC, names=("well_matched_only",))


def test_summary_counts_and_text_report_flips_against_the_baseline():
    rows = []
    for variant, wins in [("baseline", [True, False, False]), ("window_5y", [True, True, False])]:
        for window, win in zip(["covid", "pre_covid", "post_covid"], wins):
            rows.append({"variant": variant, "n_portfolios": 50, "window": window, "reference": "fixed_kappa",
                         "rolling_r2": 0.1, "rolling_sharpe": 0.5, "r2_diff": 0.01, "sharpe_diff": 0.02,
                         "rolling_better": win})
    results = pd.DataFrame(rows)
    s = er.robustness_summary(results).set_index("window")
    assert s.loc["covid", "variants_rolling_better"] == 2 and s.loc["pre_covid", "variants_rolling_better"] == 1
    text = er.summary_text(results)
    assert "_" not in text  # the text is included in LaTeX, where an underscore would not compile
    assert "covid: 2 of 2" in text and "window 5y in pre-covid" in text
    # both reference arms are reported in the text and the table
    results_gamma = results.assign(reference="fixed_gamma", rolling_better=~results["rolling_better"])
    both = pd.concat([results, results_gamma], ignore_index=True)
    both_text = er.summary_text(both)
    assert "_" not in both_text
    assert "versus fixed kappa" in both_text and "versus fixed gamma" in both_text
    assert "covid: 0 of 2" in both_text  # the gamma arm's counts are separate from the kappa arm's
    tex = er.robustness_tex(both)
    body = "\n".join(line for line in tex.splitlines() if not line.startswith("\\label"))  # a label may hold underscores
    assert "_" not in body  # variant and window names are written with spaces and hyphens
    assert "vs fixed $\\kappa$" in tex and "vs fixed $\\gamma$" in tex
    assert tex.count("better") >= 6 and tex.count("\\\\") >= 8
