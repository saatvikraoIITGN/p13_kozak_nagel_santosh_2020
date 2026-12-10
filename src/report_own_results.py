"""Generate LaTeX and chartbook outputs for own-build results."""

from pathlib import Path

import pandas as pd
from settings import config


def own_table_4_tex(df, caption, label):
    """LaTeX table of one own-build Table 4 row, in the same layout as ``table_4.table_4_tex``."""
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
        "\\begin{tabular}{lrrrrl}", "\\toprule",
        "Benchmark & $\\alpha$ paper & $\\alpha$ ours & s.e. paper & s.e. ours & Within tol. \\\\", "\\midrule",
    ]
    for r in df.itertuples():
        benchmark = r.benchmark.replace("&", "\\&")
        lines.append(f"{benchmark} & {r.alpha_paper:.2f} & {r.alpha_ours:.2f} & {r.se_paper:.2f} & "
                     f"{r.se_ours:.2f} & {'Yes' if r.passed else 'No'} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def anomaly_detail_tex(validation):
    """Per-anomaly comparison with the posted portfolios, in two side-by-side blocks of columns."""
    rows = list(validation.sort_values("correlation", ascending=False).itertuples())
    half = (len(rows) + 1) // 2
    head = "Anomaly & Corr. & Ours & Posted"
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small",
        "\\caption{Own-build portfolios against the authors' posted portfolios, by anomaly: daily return "
        "correlation and annualized mean return (\\%) of ours and of the posted series, over the common days. "
        "Anomalies are sorted by correlation. The 0.90 threshold used in the text is descriptive, not a "
        "replication tolerance.}",
        "\\label{tab:anomaly50_detail}", "\\begin{tabular}{lrrr@{\\hskip 1.5em}lrrr}", "\\toprule",
        f"{head} & {head} \\\\", "\\midrule",
    ]
    for i in range(half):
        left = rows[i]
        cells = [f"{left.anomaly} & {left.correlation:.3f} & {left.mean_ours_pct:.1f} & {left.mean_posted_pct:.1f}"]
        if i + half < len(rows):
            right = rows[i + half]
            cells.append(f"{right.anomaly} & {right.correlation:.3f} & {right.mean_ours_pct:.1f} & {right.mean_posted_pct:.1f}")
        else:
            cells.append(" & & & ")
        lines.append(" & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


OWN_TABLE_4 = [
    (
        "table_4_wfr80",
        "table_4_wfr",
        "Own-build 80 WFR portfolios (second row of the paper's Table 4; the authors do not post them). "
        "Our WFR history begins in 1970, later than the paper's September 1968 start.",
    ),
    (
        "table_4_anom50inter",
        "table_4_interactions",
        "Own-build 1,375 anomaly interaction portfolios (third row of the paper's Table 4; "
        "the authors do not post them).",
    ),
]


def render_tex(output):
    """Write the report's own-build ``.tex`` tables from the saved CSVs (no estimation, no parquet)."""
    output = Path(output)
    for source, target, caption in OWN_TABLE_4:
        path = output / f"{source}.csv"
        if not path.exists():
            print(f"Pending: {source}")
            continue
        df = pd.read_csv(path)
        caption += (
            f" {int(df['passed'].sum())} of {len(df)} benchmark cells satisfy "
            "the predetermined own-build tolerances. "
            "Estimation uses data through 2004; "
            "evaluation uses 2005--2017."
        )
        (output / f"{target}.tex").write_text(own_table_4_tex(df, caption, f"tab:{target}"))

    validation = pd.read_csv(output / "anomaly50_validation.csv")
    summary = pd.DataFrame({
        "Validation metric": [
            "Anomalies compared",
            "Average daily return correlation",
            "Correlations above 0.90",
            "Common trading days",
        ],
        "Value": [
            str(len(validation)),
            f"{validation['correlation'].mean():.3f}",
            str((validation["correlation"] > 0.9).sum()),
            str(validation["days"].min()),
        ],
    })
    summary.to_latex(
        output / "anomaly50_validation.tex",
        index=False,
        caption=(
            "Validation of independently constructed anomaly "
            "portfolios against the authors' posted returns. "
            "The correlation threshold is descriptive, not "
            "a formal replication tolerance."
        ),
        label="tab:anomaly50_validation",
        escape=True,
    )
    (output / "anomaly50_validation_detail.tex").write_text(anomaly_detail_tex(validation))


def run():
    """Convert computed replication results into report tables."""
    output = Path(config("OUTPUT_DIR"))
    for source, _, _ in OWN_TABLE_4:
        path = output / f"{source}.csv"
        if path.exists():
            pd.read_csv(path).to_parquet(output / f"{source}.parquet", index=False)
    pd.read_csv(output / "anomaly50_validation.csv").to_parquet(output / "anomaly50_validation.parquet", index=False)
    render_tex(output)
    for panel in ["a", "b"]:
        name = f"table_3{panel}_comparison"
        pd.read_csv(output / f"{name}.csv").to_parquet(output / f"{name}.parquet", index=False)

    print("Report outputs generated.")


if __name__ == "__main__":
    run()
