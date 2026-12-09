"""Tests for the Table 1 and shrinkage-path replication."""

import numpy as np
import pandas as pd
import pytest

import replicate_table_1 as rep
import scs_estimator as se
from paper_values import TABLE_1B
from pull_kozak_data import ANOMALY_DAILY_FILE, kozak_dir
from reference_portfolios import load_author_anomaly_portfolios
from replication_tolerances import REFERENCE
from returns_table import from_date_column

# The authors' file, downloaded by `doit pull:kozak` into _data/kozak.
BENCHMARK_PATH = kozak_dir() / ANOMALY_DAILY_FILE


def fake_pc_estimate(error=0.0, flip_signs=False):
    """An L2Estimate whose 50 PCs reproduce the paper's Table 1(b) rows exactly."""
    b = {f"PC{i}": 0.01 for i in range(1, 51)}
    t = {f"PC{i}": 0.1 for i in range(1, 51)}
    for pc, paper_b, paper_t in TABLE_1B:
        sign = -1 if flip_signs else 1
        b[f"PC{pc}"] = sign * paper_b + error
        t[f"PC{pc}"] = paper_t
    frame = pd.DataFrame({"portfolio": list(b), "coefficient": list(b.values()), "abs_t": list(t.values())})
    frame = frame.sort_values("abs_t", ascending=False, kind="stable", ignore_index=True)
    return se.L2Estimate(frame, 0.3, 1.0, None, 100, 1.0)


def test_table_1b_comparison_passes_for_exact_values_and_ignores_pc_signs():
    rows, overlap = rep.compare_table_1b(fake_pc_estimate(flip_signs=True))
    assert rows["within_tolerance"].all() and overlap == len(TABLE_1B)
    assert not rows["sign_matches"].any()  # reported, but not enforced


def test_table_1b_comparison_fails_when_coefficients_are_off():
    rows, _ = rep.compare_table_1b(fake_pc_estimate(error=REFERENCE.coef_abs + 0.05))
    assert not rows["within_tolerance"].any()


def test_sparsity_curve_takes_the_best_kappa_for_each_n_and_share_of_max():
    surface = se.L1L2CVResult(
        kappas=np.array([1.0, 0.1]),
        n_nonzero=np.array([1, 2, 10]),
        oos_r2=np.array([[0.00, 0.05, 0.20], [0.02, 0.10, 0.18]]),
        oos_r2_se=np.array([[0.01, 0.01, 0.02], [0.03, 0.04, 0.05]]),
        oos_sharpe=np.zeros((2, 3)),
        best_kappa_index=0,
        best_nonzero_index=2,
    )
    curve = rep.sparsity_curve(surface)
    assert curve["oos_r2"].tolist() == [0.02, 0.10, 0.20]
    assert curve["oos_r2_minus_1se"].tolist() == pytest.approx([-0.01, 0.06, 0.18])
    assert rep.share_of_max(curve, 2) == pytest.approx(0.5)
    with pytest.raises(ValueError, match="No model"):
        rep.share_of_max(curve, 5)


def test_selection_order_note_distinguishes_exact_match_from_set_match():
    base = dict.fromkeys(["kappas", "raw", "pcs", "ps_oos_r2", "ps_oos_r2_se", "raw_surface", "pc_surface"])
    exact = rep.ShrinkagePath(**base, pc_selection_order=[1, 4, 2, 9, 15])
    swapped = rep.ShrinkagePath(**base, pc_selection_order=[4, 1, 2, 9, 15])
    assert "matches" in rep.selection_order_note(exact)
    assert "differs" in rep.selection_order_note(swapped) and "known gap" in rep.selection_order_note(swapped)


def test_latex_tables_escape_percent_and_underscore():
    rows, overlap = rep.compare_table_1b(fake_pc_estimate())
    tex = rep.table_1b_tex(rows, overlap)
    assert "11 of 11 rows" in tex and "\\begin{tabular}" in tex
    checks = pd.DataFrame(
        {"statement": ["Level shrinkage is below 5% (Fig. 4a)", "A supplementary check"], "paper": [0.05, np.nan],
         "ours": [0.0518, 1.0], "rule": ["x", "y"], "passed": [True, True], "preregistered": [True, False]}
    )
    out = rep.figure_checks_tex(checks, "Exact order differs: [4, 1] vs [1, 4].")
    assert "below 5\\% (Fig. 4a)" in out and "1 of 1 pre-set criteria hold" in out
    assert "$^\\dagger$" in out  # the supplementary row is marked and not counted


@pytest.mark.reference_data(ANOMALY_DAILY_FILE)
def test_reference_data_replicates_table_1b_and_the_shrinkage_path(tmp_path):
    table = from_date_column(load_author_anomaly_portfolios(BENCHMARK_PATH))
    path, rows, checks = rep.build_replication_outputs(table, tmp_path)
    assert rows["within_tolerance"].all()
    pre = checks[checks["preregistered"]]
    failed = pre[~pre["passed"]]
    # every pre-set criterion holds except the exact selection order, which is reported as a failure
    assert list(failed["statement"]) == ["First four PCs selected, in the paper's exact order (PC1, PC4, PC2, PC9)"], failed
    supplementary = checks[~checks["preregistered"]]
    assert len(supplementary) == 2 and supplementary["passed"].all()
    for name in ["table_1b_replication.tex", "replication_figure_checks.tex", "shrinkage_path_l2.csv",
                 "fig3_dual_penalty_oos_r2.png", "fig4a_l2_model_selection.png",
                 "fig4b_sparsity.png", "fig_oos_sharpe_l2.png"]:
        assert (tmp_path / name).is_file()
    assert set(path.pc_selection_order[:4]) == {1, 2, 4, 9}


def test_level_shrinkage_note_says_when_the_peak_is_above_the_papers_bound():
    base = dict.fromkeys(["kappas", "raw", "pcs", "raw_surface", "pc_surface", "ps_oos_r2_se"])
    above = rep.ShrinkagePath(**base, ps_oos_r2=np.array([0.01, 0.0518]), pc_selection_order=[1])
    below = rep.ShrinkagePath(**base, ps_oos_r2=np.array([0.01, 0.04]), pc_selection_order=[1])
    assert "slightly ABOVE" in rep.level_shrinkage_note(above) and "figure-reading tolerance" in rep.level_shrinkage_note(above)
    assert "below the paper" in rep.level_shrinkage_note(below)
