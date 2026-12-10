"""Re-typeset the report's LaTeX tables from the saved CSV results. No estimation is run.

Every table the report shows is written by the script that estimates it. This module calls
the same table-writing functions on the CSV files those scripts already saved, so a change in
table layout or caption wording can be applied without recomputing anything. The CSV (and
parquet) files are only read, never written.

    uv run python src/render_report_tables.py

Tables written to OUTPUT_DIR: table_3a/b_replication.tex, table_4_replication.tex,
table_4_wfr.tex, table_4_interactions.tex, update_table_4.tex, anomaly50_validation.tex and
anomaly50_validation_detail.tex.
"""

from pathlib import Path

import pandas as pd

from report_own_results import render_tex
from settings import config
from table_3 import render_table_3
from table_4 import table_4_tex
from update_through_2025 import update_table_4_tex


def render_all(output):
    """Write every report table that can be typeset from saved CSV files."""
    output = Path(output)
    for panel in ("a", "b"):
        render_table_3(output, panel)
    comparison = pd.read_csv(output / "table_4_replication.csv")
    (output / "table_4_replication.tex").write_text(table_4_tex(comparison, None))
    (output / "update_table_4.tex").write_text(update_table_4_tex(pd.read_csv(output / "update_table_4.csv")))
    render_tex(output)


if __name__ == "__main__":
    render_all(config("OUTPUT_DIR"))
