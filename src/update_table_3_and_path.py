"""The update, part 2: Table 3 and the shrinkage path re-estimated through 2025.

Issue #16 asks for every main exhibit to be re-estimated with data through the
present. ``update_through_2025.py`` covers Tables 1 and 4; this module covers
the other two, on the own-build portfolios (the authors' posted data end in
2017):

- **Table 3, both panels.** The paper's PC-based SDF on the interaction
  portfolios (panel a: 1,375 anomaly interactions; panel b: the WRDS
  financial-ratio interactions), estimated with the same settings as the
  replication (``table_3.estimate_table_3``: two-fold cross-validation, the
  paper's start date), once ending in 2017 and once ending at ``END_DATE``.
- **The shrinkage path.** Figures 4(a) and 4(b) on the 50 own-build anomaly
  portfolios (``replicate_table_1.run_replication``), once for 1973-2017 and
  once for 1973 through ``END_DATE``. The figures for the longer sample are
  written with an ``update_`` prefix, so they never overwrite the replication's.

Each exhibit gets a table (``.tex``, ``.csv`` and ``.parquet``) and a sentence,
generated from the numbers, that says whether the result held up. Each panel
runs as its own command so that only one large interaction table is in memory
at a time:

    python src/update_table_3_and_path.py table3 a <returns table> --output <dir>
    python src/update_table_3_and_path.py table3 b <returns table> --output <dir>
    python src/update_table_3_and_path.py path <returns table> --output <dir>
"""

import argparse
from pathlib import Path

import pandas as pd

import replicate_table_1 as rt1
from returns_table import load_returns_table
from settings import config
from table_3 import estimate_table_3

PAPER_END = "2017-12-31"
UPDATE_END = f"{config('END_DATE'):%Y-%m-%d}"
N_TOP = 11
PANEL_LABELS = {"a": "anomaly-interaction", "b": "financial-ratio-interaction"}
PATH_START = "1973-11-01"  # the paper's 50-anomaly sample start


def _tex(text):
    """Escape LaTeX special characters."""
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def _years(start, end):
    return f"{pd.Timestamp(start):%Y}-{pd.Timestamp(end):%Y}"


# --------------------------------------------------------------------------
# Table 3
# --------------------------------------------------------------------------
def _table_3_row(fit, clean):
    top = fit.coefficients.head(N_TOP)
    return {
        "sample": _years(clean.index.min(), clean.index.max()),
        "start": clean.index.min(),
        "end": clean.index.max(),
        "n_obs": len(clean),
        "n_portfolios": clean.shape[1] - 1,
        "kappa": float(fit.kappa),
        "cv_r2": float(fit.cv.oos_r2[fit.cv.best_index]),
        "top_factors": ", ".join(top["portfolio"]),
    }


def update_table_3(table, panel, paper_end=PAPER_END, update_end=UPDATE_END):
    """Table 3 for one panel, estimated through ``paper_end`` and through ``update_end``.

    Returns ``(rows, overlap)``: one row per sample, and how many of the paper-
    sample fit's 11 largest PCs (by |t|) are also among the longer sample's.
    """
    fits = [estimate_table_3(table, panel, end=end) for end in (paper_end, update_end)]
    rows = pd.DataFrame([_table_3_row(fit, clean) for fit, clean in fits])
    first, second = (set(fit.coefficients.head(N_TOP)["portfolio"]) for fit, _ in fits)
    return rows, len(first & second)


def table_3_sentence(rows, overlap, panel):
    """Whether Table 3's result held up when the sample is extended."""
    early, late = rows.iloc[0], rows.iloc[-1]
    held = "largely the same" if overlap >= N_TOP // 2 + 1 else "largely different"
    return (
        f"Table 3({panel}): extending the sample from {early['sample']} to "
        f"{late['sample']} moves the cross-validated kappa from {early['kappa']:.2f} to {late['kappa']:.2f} "
        f"and the cross-validated R$^2$ from {early['cv_r2']:.2f} to {late['cv_r2']:.2f}; {overlap} of the "
        f"{N_TOP} largest principal components by |t| are the same in both samples, so the SDF is carried "
        f"by {held} components."
    )


def table_3_tex(rows, overlap, panel):
    """LaTeX table comparing the two samples for one Table 3 panel."""
    caption = _tex(
        f"Update of Table 3({panel}) on the own-build {PANEL_LABELS[panel]} portfolios: the PC-based SDF "
        f"estimated on the paper's sample and on the sample extended through {pd.Timestamp(rows.iloc[-1]['end']):%Y}, "
        f"with the replication's settings (two-fold cross-validation). "
    ) + table_3_sentence(rows, overlap, panel)
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}",
        f"\\label{{tab:update_3{panel}}}", "\\begin{tabular}{lrrrrp{5.5cm}}", "\\toprule",
        "Sample & Days & Portfolios & $\\kappa$ & CV $R^2$ & Largest PCs by $|t|$ \\\\", "\\midrule",
    ]
    for r in rows.itertuples():
        lines.append(
            f"{r.sample} & {r.n_obs:,} & {r.n_portfolios:,} & {r.kappa:.2f} & {r.cv_r2:.2f} & {_tex(r.top_factors)} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_table_3_update(table, panel, output_dir, paper_end=PAPER_END, update_end=UPDATE_END):
    """Run the Table 3 update for one panel and write its outputs."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows, overlap = update_table_3(table, panel, paper_end, update_end)
    stem = f"update_table_3{panel}"
    rows.assign(top11_overlap=overlap).to_csv(output_dir / f"{stem}.csv", index=False)
    rows.assign(top11_overlap=overlap).to_parquet(output_dir / f"{stem}.parquet", index=False)
    (output_dir / f"{stem}.tex").write_text(table_3_tex(rows, overlap, panel))
    (output_dir / f"{stem}_summary.txt").write_text(table_3_sentence(rows, overlap, panel) + "\n")
    return rows, overlap


# --------------------------------------------------------------------------
# Shrinkage path (Figs. 4a and 4b)
# --------------------------------------------------------------------------
def _path_row(label, path):
    raw_curve = rt1.sparsity_curve(path.raw_surface)
    pc_curve = rt1.sparsity_curve(path.pc_surface)
    n_assets = int(raw_curve["n_factors"].max())

    def share(curve, n):
        return rt1.share_of_max(curve, n) if n in set(curve["n_factors"]) else float("nan")

    return {
        "sample": label,
        "kappa": float(path.raw.kappa),
        "peak_oos_r2": float(path.raw.cv.oos_r2.max()),
        "peak_level_shrinkage_r2": float(path.ps_oos_r2.max()),
        "share_2_pcs": share(pc_curve, 2),
        "share_10_pcs": share(pc_curve, min(10, n_assets)),
        "share_10_raw": share(raw_curve, min(10, n_assets)),
    }


def update_path(table, start=PATH_START, paper_end=PAPER_END, update_end=UPDATE_END):
    """The shrinkage path on the paper's sample and on the extended sample.

    Returns ``(rows, extended_path)``; ``extended_path`` is drawn as the updated figures.
    """
    rows, extended = [], None
    for end in (paper_end, update_end):
        sub = table.loc[(table.index >= pd.Timestamp(start)) & (table.index <= pd.Timestamp(end))]
        path = rt1.run_replication(sub)
        rows.append(_path_row(_years(sub.index.min(), sub.index.max()), path))
        extended = path
    return pd.DataFrame(rows), extended


def path_sentence(rows):
    """Whether the shrinkage-path findings held up when the sample is extended."""
    early, late = rows.iloc[0], rows.iloc[-1]
    pcs_still_sparse = late["share_2_pcs"] >= 0.5 and late["share_10_raw"] < late["share_10_pcs"]
    return (
        f"Shrinkage path: extending the sample from {early['sample']} to {late['sample']} moves the "
        f"cross-validated kappa from {early['kappa']:.2f} to {late['kappa']:.2f} and the peak out-of-sample "
        f"R$^2$ from {early['peak_oos_r2']:.2f} to {late['peak_oos_r2']:.2f}. Two PCs reach "
        f"{late['share_2_pcs']:.0%} of the maximal out-of-sample R$^2$ (against {early['share_2_pcs']:.0%}), "
        f"ten PCs {late['share_10_pcs']:.0%} and ten raw portfolios {late['share_10_raw']:.0%}, so the paper's "
        f"finding that a few PCs, not a few characteristics, carry the SDF "
        f"{'still holds' if pcs_still_sparse else 'does not clearly hold'} on the longer sample."
    ).replace("%", "\\%")


def path_tex(rows):
    """LaTeX table of the shrinkage-path summary on both samples."""
    caption = (
        "Update of the shrinkage path (Figures 4a and 4b) on the 50 own-build anomaly portfolios: "
        "the cross-validated $\\kappa$, the peak out-of-sample $R^2$ of the L2 model and of level shrinkage, "
        "and the share of the maximal out-of-sample $R^2$ reached with few factors. "
    ) + path_sentence(rows)
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", "\\label{tab:update_path}",
        "\\begin{tabular}{lrrrrrr}", "\\toprule",
        "Sample & $\\kappa$ & Peak OOS $R^2$ & Level shrinkage & 2 PCs & 10 PCs & 10 raw \\\\", "\\midrule",
    ]
    for r in rows.itertuples():
        lines.append(
            f"{r.sample} & {r.kappa:.2f} & {r.peak_oos_r2:.2f} & {r.peak_level_shrinkage_r2:.2f} & "
            f"{r.share_2_pcs:.0%} & {r.share_10_pcs:.0%} & {r.share_10_raw:.0%} \\\\".replace("%", "\\%")
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_path_update(table, output_dir, start=PATH_START, paper_end=PAPER_END, update_end=UPDATE_END):
    """Run the shrinkage-path update and write the table, sentence and ``update_`` figures."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows, extended = update_path(table, start, paper_end, update_end)
    rows.to_csv(output_dir / "update_shrinkage_path.csv", index=False)
    rows.to_parquet(output_dir / "update_shrinkage_path.parquet", index=False)
    (output_dir / "update_shrinkage_path.tex").write_text(path_tex(rows))
    (output_dir / "update_shrinkage_path_summary.txt").write_text(path_sentence(rows) + "\n")
    rt1._plot_figures(extended, output_dir, prefix="update_")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="what", required=True)
    t3 = sub.add_parser("table3")
    t3.add_argument("panel", choices=["a", "b"])
    t3.add_argument("path", type=Path)
    sp = sub.add_parser("path")
    sp.add_argument("path", type=Path)
    for p in (t3, sp):
        p.add_argument("--output", type=Path, default=Path(config("OUTPUT_DIR")))
    args = parser.parse_args()
    table = load_returns_table(args.path)
    if args.what == "table3":
        rows, overlap = build_table_3_update(table, args.panel, args.output)
        print(rows.to_string(index=False))
        print(table_3_sentence(rows, overlap, args.panel))
    else:
        print(build_path_update(table, args.output).to_string(index=False))
