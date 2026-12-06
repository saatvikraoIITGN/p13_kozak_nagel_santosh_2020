"""Tests that the typeset paper tables contain every transcribed value."""

from make_paper_tables import _escape, build_paper_tables
from paper_values import TABLE_1A, TABLE_4


def test_tables_are_written_with_all_rows(tmp_path):
    paths = build_paper_tables(tmp_path)
    assert {p.name for p in paths} >= {"paper_table_1a.tex", "paper_table_4.tex"}
    text_1a = (tmp_path / "paper_table_1a.tex").read_text()
    for name, b, t in TABLE_1A:
        assert f"{b:.2f}" in text_1a and f"{t:.2f}" in text_1a
    text_4 = (tmp_path / "paper_table_4.tex").read_text()
    for cells in TABLE_4.values():
        for alpha, se in cells.values():
            assert f"{alpha:.2f} ({se:.2f})" in text_4


def test_latex_special_characters_are_escaped():
    assert _escape("a_b & 5%") == "a\\_b \\& 5\\%"
