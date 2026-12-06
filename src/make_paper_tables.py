"""Typeset the paper's published values (Tables 1, 3, 4) as LaTeX tables.

Reads src/paper_values.py and writes .tex fragments to OUTPUT_DIR so that the
report contains no hand-typed statistics. These are the targets that the
replication output is compared against.
"""

from pathlib import Path

from paper_values import TABLE_1A, TABLE_1B, TABLE_3A, TABLE_3B, TABLE_4
from paper_values import TABLE_4_BENCHMARKS
from settings import config

OUTPUT_DIR = Path(config("OUTPUT_DIR"))


def _escape(text):
    """Escape LaTeX special characters in a label."""
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def factor_table(rows, label_header, caption, label):
    """Return a LaTeX table of (label, b, |t|) rows with a takeaway caption."""
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        "\\begin{tabular}{lrr}",
        "\\toprule",
        f"{label_header} & $b$ & $|t|$ \\\\",
        "\\midrule",
    ]
    for name, b, t in rows:
        lines.append(f"{_escape(str(name))} & {b:.2f} & {t:.2f} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def alpha_table(caption, label):
    """Return a LaTeX table of the paper's Table 4 alphas (standard errors)."""
    header = " & ".join(_escape(b) for b in TABLE_4_BENCHMARKS)
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        "\\begin{tabular}{l" + "r" * len(TABLE_4_BENCHMARKS) + "}",
        "\\toprule",
        f"SDF factors & {header} \\\\",
        "\\midrule",
    ]
    for factors, cells in TABLE_4.items():
        values = " & ".join(
            f"{cells[b][0]:.2f} ({cells[b][1]:.2f})" for b in TABLE_4_BENCHMARKS
        )
        lines.append(f"{_escape(factors)} & {values} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_paper_tables(output_dir=OUTPUT_DIR):
    """Write all paper-value tables to output_dir and return the file paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    tables = {
        "paper_table_1a.tex": factor_table(
            TABLE_1A,
            "Anomaly portfolio",
            "Published Table 1(a): largest SDF factors among the 50 anomaly "
            "portfolios. Industry relative reversals (low volatility) is the "
            "only factor with $|t| > 3$, the benchmark our replication targets.",
            "tab:paper_1a",
        ),
        "paper_table_1b.tex": factor_table(
            TABLE_1B,
            "PC",
            "Published Table 1(b): largest SDF factors among the principal "
            "components of the 50 anomaly portfolios. PC4 is the largest "
            "factor, so shrinkage does not simply keep the first PCs.",
            "tab:paper_1b",
        ),
        "paper_table_3a.tex": factor_table(
            TABLE_3A,
            "PC",
            "Published Table 3(a): largest SDF factors among PCs of 1,375 "
            "interaction portfolios of the 50 anomalies.",
            "tab:paper_3a",
        ),
        "paper_table_3b.tex": factor_table(
            TABLE_3B,
            "PC",
            "Published Table 3(b): largest SDF factors among PCs of 3,400 "
            "interaction portfolios of the 80 WFR characteristics.",
            "tab:paper_3b",
        ),
        "paper_table_4.tex": alpha_table(
            "Published Table 4: annualized out-of-sample alpha (\\%, standard "
            "error in parentheses) over the withheld 2005--2017 sample. Alphas "
            "against the PC-sparse benchmark are smallest, so a few PCs span "
            "most of the MVE portfolio's returns.",
            "tab:paper_4",
        ),
    }
    paths = []
    for name, content in tables.items():
        path = output_dir / name
        path.write_text(content)
        paths.append(path)
    return paths


if __name__ == "__main__":
    build_paper_tables()
