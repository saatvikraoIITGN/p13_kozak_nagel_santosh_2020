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


def test_variant_specs_change_only_the_named_parameter():
    base = er.variant_spec("baseline", SPEC)
    assert er.variant_spec("window_5y", SPEC).rolling_window_months == 60
    assert er.variant_spec("window_5y", SPEC).window_type == "rolling"
    assert er.variant_spec("reestimate_annual", SPEC).reestimation_months == 12
    changed = dataclasses.asdict(er.variant_spec("reestimate_quarterly", SPEC))
    expected = dataclasses.asdict(base) | {"reestimation_months": 3}
    assert changed == expected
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
    base = results[(results["variant"] == "baseline") & (results["reference"] == "fixed_kappa")].set_index("window")
    main = verdicts[verdicts["reference"] == "fixed_kappa"].set_index("window")
    assert base["r2_diff"].round(12).equals(main["r2_diff"].round(12))
    assert (base["rolling_better"] == main["verdict"].str.endswith("better")).all()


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
    assert "covid: 2 of 2" in text and "window_5y in pre-covid" in text
    assert "better" in er.robustness_tex(results) or "no clear" in er.robustness_tex(results)
