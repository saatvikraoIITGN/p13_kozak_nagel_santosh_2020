"""Tests for the Table 3 and shrinkage-path update, on a small synthetic world."""

import pandas as pd
import pytest

import update_table_3_and_path as up
from test_walk_forward import world

# The synthetic world runs 2001-2007; "paper" and "update" ends inside it.
PAPER_END, UPDATE_END = "2005-12-31", "2007-12-31"


@pytest.fixture(scope="module")
def table():
    return world(n_assets=8)


def test_table_3_update_estimates_both_samples_with_the_replication_settings(table):
    rows, overlap = up.update_table_3(table, "a", PAPER_END, UPDATE_END)
    assert list(rows["end"].dt.year) == [2005, 2007]
    assert rows.loc[0, "n_obs"] < rows.loc[1, "n_obs"]
    assert (rows["n_portfolios"] == 8).all()
    assert 0 <= overlap <= up.N_TOP
    assert all(r.startswith("PC") for r in rows.loc[0, "top_factors"].split(", "))


def test_table_3_outputs_and_sentence_are_generated_from_the_numbers(table, tmp_path):
    rows, overlap = up.build_table_3_update(table, "b", tmp_path, PAPER_END, UPDATE_END)
    for name in ("update_table_3b.csv", "update_table_3b.parquet", "update_table_3b.tex", "update_table_3b_summary.txt"):
        assert (tmp_path / name).is_file(), name
    sentence = (tmp_path / "update_table_3b_summary.txt").read_text()
    assert f"{rows.loc[0, 'kappa']:.2f} to {rows.loc[1, 'kappa']:.2f}" in sentence
    assert f"{overlap} of the {up.N_TOP} largest" in sentence
    tex = (tmp_path / "update_table_3b.tex").read_text()
    assert "\\label{tab:update_3b}" in tex and tex.count("\\\\") >= 3
    assert pd.read_parquet(tmp_path / "update_table_3b.parquet")["top11_overlap"].iloc[0] == overlap


def test_the_replication_default_still_ends_in_2017(table):
    from table_3 import estimate_table_3

    _, clean = estimate_table_3(table, "a", end="2005-12-31")
    assert clean.index.max() <= pd.Timestamp("2005-12-31")
    _, default = estimate_table_3(table, "a")  # paper end by default
    assert default.index.max() <= pd.Timestamp("2017-12-31")


def test_path_update_writes_prefixed_figures_without_touching_the_replications(table, tmp_path):
    (tmp_path / "fig4a_l2_model_selection.png").write_bytes(b"replication")
    rows = up.build_path_update(table, tmp_path, "2001-01-01", PAPER_END, UPDATE_END)
    assert len(rows) == 2 and rows.loc[1, "sample"].endswith("2007")
    for name in ("update_fig4a_l2_model_selection.png", "update_fig4b_sparsity.png",
                 "update_fig3_dual_penalty_oos_r2.png", "update_fig_oos_sharpe_l2.png",
                 "update_shrinkage_path.parquet", "update_shrinkage_path.tex"):
        assert (tmp_path / name).is_file(), name
    assert (tmp_path / "fig4a_l2_model_selection.png").read_bytes() == b"replication"
    summary = (tmp_path / "update_shrinkage_path_summary.txt").read_text()
    assert f"{rows.loc[0, 'kappa']:.2f} to {rows.loc[1, 'kappa']:.2f}" in summary
    assert ("still holds" in summary) or ("does not clearly hold" in summary)
    assert "\\%" in summary and "%" not in summary.replace("\\%", "")
