"""The report's result-dependent sentences follow the saved outputs and the pre-registered rule."""

import re
from pathlib import Path

import pandas as pd
import pytest

import evaluate_extension as ev
import report_prose as rp

REPO = Path(__file__).resolve().parents[1]


def metrics(rolling, fixed_kappa, fixed_gamma):
    """rolling etc. are {window: (r2, sharpe)}."""
    rows = []
    for arm, values in (("rolling", rolling), ("fixed_kappa", fixed_kappa), ("fixed_gamma", fixed_gamma)):
        for window, (r2, sharpe) in values.items():
            rows.append({"window": window, "arm": arm, "n_days": 100, "oos_r2": r2, "oos_sharpe": sharpe})
    return pd.DataFrame(rows)


def test_wins_follow_the_rule_both_metrics_must_be_higher():
    m = metrics(
        rolling={"covid": (0.2, 1.0), "pre_covid": (0.2, 0.5), "post_covid": (0.1, 0.9)},
        fixed_kappa={"covid": (0.1, 0.9), "pre_covid": (0.1, 0.6), "post_covid": (0.2, 0.8)},
        fixed_gamma={"covid": (0.3, 0.9), "pre_covid": (0.1, 0.4), "post_covid": (0.0, 0.0)},
    )
    assert rp.wins(m) == ["covid"]  # pre_covid: Sharpe lower; post_covid: R2 lower
    assert rp.wins(m, "fixed_gamma") == ["pre_covid", "post_covid"]
    verdicts = ev.verdicts(m)
    assert list(verdicts["verdict"]) == ["rolling better", "no clear improvement", "no clear improvement"]


def test_tex_conversion_keeps_percent_signs_from_swallowing_the_rest_of_the_line():
    out = rp.to_tex('Alpha is 17.9% a year; R^2 rises; "no clear improvement" in covid, pre-covid and post-covid; kappa and gamma.')
    assert r"17.9\% a year" in out and "R$^2$" in out and "``no clear improvement''" in out
    assert "COVID-19" in out and "pre-COVID" in out and "post-COVID" in out and r"$\kappa$" in out and r"$\gamma$" in out
    assert not re.search(r"(?<!\\)%", out)


def test_generated_prose_matches_the_saved_outputs():
    out = REPO / "_output"
    needed = ["extension_metrics.parquet", "extension_metrics_35.parquet", "extension_robustness.parquet",
              "extension_summary.txt", "extension_robustness_summary.txt", "update_summary.txt", "update_table_4.csv"]
    if not all((out / n).exists() for n in needed):
        pytest.skip("extension and update outputs are not built")
    text = rp.build(out)
    main = pd.read_parquet(out / "extension_metrics.parquet")
    wins = rp.wins(main)
    for window in ("covid", "pre_covid", "post_covid"):
        verdict = ev.verdicts(main[main["window"] == window]).iloc[0]["verdict"]
        assert (window in wins) == verdict.endswith("better")
    # the verdict printed in the generated summary is the verdict of the rule, window by window
    for window, label in (("covid", "COVID-19"), ("pre_covid", "pre-COVID"), ("post_covid", "post-COVID")):
        verdict = ev.verdicts(main[main["window"] == window]).iloc[0]["verdict"]
        assert re.search(rf"In the {label} window \([0-9-]+\) the verdict is ``{verdict}''", text), (label, verdict)
    assert "covid" not in text.lower().replace("covid-19", "").replace("pre-covid", "").replace("post-covid", "")


def test_report_takes_its_result_sentences_from_the_generated_file_and_lists_all_four_authors():
    tex = (REPO / "reports" / "report.tex").read_text()
    for macro in ("ExtensionResultsText", "ExtensionRobustnessText", "ExtensionLimitsText", "ExtensionHeadline",
                  "ExtensionConclusionText", "UpdateSummaryText"):
        assert f"\\{macro}" in tex, macro
    # raw summaries contain % and ^ and must not be input directly
    assert "update_summary.txt}" not in tex.split("\\begin{document}")[1]
    for name in ("Saatvik Rao", "Lena Nezamzadeh", "Jake Schulgasser", "Christo Ekimov"):
        assert name in tex.split("\\author{")[1].split("}")[0]
    import tomllib

    contributors = tomllib.loads((REPO / "chartbook.toml").read_text())["project"]["contributors"]
    assert "Christo Ekimov" in contributors and "cekimov" not in contributors and len(contributors) == 4
