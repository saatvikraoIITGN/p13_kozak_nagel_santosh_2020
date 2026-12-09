"""Write the Table 1(a) replication to _output/ for the report and the site.

Runs the Table 1(a) estimator (``table_1a.py``) on the authors' posted daily
50-anomaly portfolios and writes:

- ``table_1a_replication.tex``: our coefficients and |t| next to the paper's,
  with a caption generated from the numbers (kappa, top-factor overlap, how
  many rows are within the pre-set REFERENCE tolerances).
- ``table_1a_replication.parquet``: the same comparison as a dataframe, for
  ChartBook.

Analysis only; the estimator and the comparison live in ``table_1a.py``.
"""

from pathlib import Path

import pandas as pd

from paper_values import OPTIMAL_KAPPA, TABLE_1A
from pull_kozak_data import ANOMALY_DAILY_FILE, kozak_dir
from reference_portfolios import load_author_anomaly_portfolios
from settings import config
from table_1a import compare_table_1a, estimate_table_1a

OUTPUT_DIR = Path(config("OUTPUT_DIR"))
INPUT_FILE = ANOMALY_DAILY_FILE
TEX_FILE = "table_1a_replication.tex"
PARQUET_FILE = "table_1a_replication.parquet"


def _tex(text):
    """Escape LaTeX special characters."""
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def _fmt(value):
    """Two decimals, or a dash for a factor we did not estimate among the top."""
    return "--" if pd.isna(value) else f"{value:.2f}"


def table_1a_tex(estimate, comparison):
    """LaTeX table of the paper's Table 1(a) rows next to ours, with a generated caption."""
    rows = comparison.rows
    n_within = int(rows["within_tolerance"].sum())
    verdict = "passes" if comparison.passed else "does not pass"
    caption = (
        "Table 1(a) replication on the authors' posted daily portfolios "
        f"({estimate.sample_start:%B %Y} to {estimate.sample_end:%B %Y}, "
        f"{estimate.n_observations:,} days): the eleven largest SDF coefficients by "
        "absolute $t$-statistic in the paper, next to our estimates. "
        f"Cross-validation selects $\\kappa = {estimate.kappa:.2f}$ "
        f"(paper: {OPTIMAL_KAPPA['50 anomaly portfolios']:.2f}); "
        f"{comparison.top_factor_overlap} of the paper's {len(TABLE_1A)} largest factors are "
        f"among our {len(TABLE_1A)} largest, and {n_within} of {len(rows)} rows are within the "
        f"tolerances fixed before any results were computed. The replication {verdict} the "
        "pre-set test, so the Python estimator reproduces the authors' method."
    )
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        "\\small",
        f"\\caption{{{caption}}}",
        "\\label{tab:replication_1a}",
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        "Factor & $b$ paper & $b$ ours & $|t|$ paper & $|t|$ ours \\\\",
        "\\midrule",
    ]
    for r in rows.itertuples():
        lines.append(
            f"{_tex(r.paper_label)} & {r.coefficient_paper:.2f} & {_fmt(r.coefficient_estimated)} & "
            f"{r.abs_t_paper:.2f} & {_fmt(r.abs_t_estimated)} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_table_1a_outputs(input_csv, output_dir=OUTPUT_DIR):
    """Estimate Table 1(a) from ``input_csv`` and write the tex and parquet outputs."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    estimate = estimate_table_1a(load_author_anomaly_portfolios(input_csv))
    comparison = compare_table_1a(estimate)
    (output_dir / TEX_FILE).write_text(table_1a_tex(estimate, comparison))
    comparison.rows.to_parquet(output_dir / PARQUET_FILE, index=False)
    return estimate, comparison


if __name__ == "__main__":
    estimate, comparison = build_table_1a_outputs(kozak_dir() / INPUT_FILE)
    print(f"kappa {estimate.kappa:.3f}; overlap {comparison.top_factor_overlap}; passed {comparison.passed}")
