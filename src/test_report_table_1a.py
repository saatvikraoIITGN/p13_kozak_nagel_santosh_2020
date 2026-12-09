"""Tests for the Table 1(a) report outputs."""

import numpy as np
import pandas as pd
import pytest

from paper_values import TABLE_1A
from pull_kozak_data import kozak_dir
from report_table_1a import INPUT_FILE, build_table_1a_outputs, table_1a_tex
from table_1a import Table1AComparison, Table1AEstimate


def _fake(passed=True, missing_one=False):
    rows = pd.DataFrame(
        {
            "paper_label": [label for label, _, _ in TABLE_1A],
            "coefficient_paper": [b for _, b, _ in TABLE_1A],
            "coefficient_estimated": [b for _, b, _ in TABLE_1A],
            "abs_t_paper": [t for _, _, t in TABLE_1A],
            "abs_t_estimated": [t for _, _, t in TABLE_1A],
            "within_tolerance": True,
        }
    )
    if missing_one:
        rows.loc[0, ["coefficient_estimated", "abs_t_estimated"]] = np.nan
        rows.loc[0, "within_tolerance"] = False
    estimate = Table1AEstimate(
        coefficients=pd.DataFrame(), kappa=0.283, cv_r2=0.24, n_observations=11141,
        sample_start=pd.Timestamp("1973-11-01"), sample_end=pd.Timestamp("2017-12-29"),
    )
    comparison = Table1AComparison(rows=rows, top_factor_overlap=11, kappa_abs_log_error=0.06, passed=passed)
    return estimate, comparison


def test_caption_is_generated_from_the_numbers():
    tex = table_1a_tex(*_fake())
    assert "\\kappa = 0.28" in tex and "11 of the paper's 11" in tex
    assert "11 of 11 rows are within" in tex and "passes the" in tex
    assert "November 1973 to December 2017" in tex and "11,141 days" in tex


def test_failing_and_missing_rows_are_shown_honestly():
    tex = table_1a_tex(*_fake(passed=False, missing_one=True))
    assert "does not pass" in tex and "10 of 11 rows" in tex
    assert " & -- & " in tex  # a factor not estimated is a dash, not a number


def test_one_row_per_paper_factor_and_escaped_labels():
    tex = table_1a_tex(*_fake())
    body = tex.split("\\midrule")[1].split("\\bottomrule")[0].strip().splitlines()
    assert len(body) == len(TABLE_1A)
    assert "_" not in "".join(body).replace("\\_", "")


@pytest.mark.reference_data(INPUT_FILE)
def test_writes_tex_and_parquet_on_the_authors_data(tmp_path):
    _, comparison = build_table_1a_outputs(kozak_dir() / INPUT_FILE, tmp_path)
    assert comparison.passed
    assert (tmp_path / "table_1a_replication.tex").is_file()
    assert len(pd.read_parquet(tmp_path / "table_1a_replication.parquet")) == len(TABLE_1A)
