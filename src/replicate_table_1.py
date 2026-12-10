"""Replicate Table 1 and the cross-validated shrinkage path on a returns table.

Analysis only: all estimation lives in ``scs_estimator.py`` and the published
numbers in ``paper_values.py``. For a returns table of the 50 anomaly
portfolios (the authors' posted data for the REFERENCE tier, or our own build
for the OWN_BUILD tier) this module

- estimates Table 1(a) (raw portfolios) and Table 1(b) (their PCs) at the
  cross-validated optimal kappa,
- computes the shrinkage path: the L2 cross-validation curve and OOS Sharpe
  ratio (Fig. 4a), the Pastor-Stambaugh level-shrinkage benchmark (Fig. 4a),
  the dual-penalty OOS R^2 surface over kappa and number of factors (Fig. 3),
  and the best OOS R^2 for each number of factors (Fig. 4b),
- compares every published statement with our result using the tolerances in
  ``replication_tolerances.py`` (fixed before results were computed), and
- writes tables, figures, and code-generated captions to ``_output``.

Comparison conventions. Table 1(b) coefficients are compared in absolute
value: the sign of a principal-component coefficient is not identified (it
flips with the orientation of the eigenvector), so signs are reported but not
enforced for PCs. Raw-portfolio signs are enforced in ``table_1a.py``.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import scs_estimator as se
from paper_values import (
    FIGURE_VALUES,
    OPTIMAL_KAPPA,
    PC_SELECTION_ORDER_50_ANOMALIES,
    TABLE_1B,
)
from replication_tolerances import REFERENCE, Tolerances
from returns_table import MARKET_COLUMN, complete_cases, portfolio_columns
from settings import config

OUTPUT_DIR = Path(config("OUTPUT_DIR"))
N_FIRST_SELECTED = 4  # the paper names the first four PCs the dual penalty selects
KAPPA_KEY = "50 anomaly portfolios"


@dataclass(frozen=True)
class ShrinkagePath:
    """Everything needed for Figs. 3-4 and the figure-value checks."""

    kappas: np.ndarray
    raw: se.L2Estimate
    pcs: se.L2Estimate
    ps_oos_r2: np.ndarray
    ps_oos_r2_se: np.ndarray
    raw_surface: se.L1L2CVResult
    pc_surface: se.L1L2CVResult
    pc_selection_order: list  # 1-based PC numbers, in order of entry


def run_replication(table, tolerances_gridsize=se.DEFAULT_GRIDSIZE):
    """Run every estimate behind Table 1 and the shrinkage path on a returns table."""
    table = complete_cases(table)
    ports = portfolio_columns(table)
    returns = table[ports].to_numpy(float)
    market = table[MARKET_COLUMN].to_numpy(float)

    raw = se.estimate_l2(returns, market, ports, gridsize=tolerances_gridsize)
    # As in the authors' code, the PC run builds its own kappa grid from the
    # rotated data rather than reusing the raw run's grid.
    pcs = se.estimate_l2(
        returns, market, ports, gridsize=tolerances_gridsize, rotate_pcs=True
    )
    residuals, _ = se.demarket(returns, market)
    pc_returns = residuals @ se.pc_rotation(residuals)
    kappas = raw.cv.kappas
    n_obs, n_assets = residuals.shape

    ps_oos, ps_se = se.cross_validate_level_shrinkage(residuals, kappas)
    n_grid = np.unique(np.concatenate([se.sparsity_grid(n_assets), [n_assets]]))
    raw_surface = se.cross_validate_l1l2(residuals, kappas, n_grid)
    pc_surface = se.cross_validate_l1l2(pc_returns, kappas, n_grid)

    pc_cov, pc_mean = se.regularized_covariance(pc_returns), pc_returns.mean(axis=0)
    penalty = float(se.kappa_to_penalty(raw.kappa, pc_cov, n_obs))
    order = [i + 1 for i in se.l1l2_selection_order(pc_cov, pc_mean, penalty)]
    return ShrinkagePath(kappas, raw, pcs, ps_oos, ps_se, raw_surface, pc_surface, order)


# --------------------------------------------------------------------------
# Sparsity curves (Fig. 4b)
# --------------------------------------------------------------------------
def sparsity_curve(surface):
    """Best OOS R^2 (over kappa) for each number of factors, with its -1 s.e. bound."""
    best_rows = surface.oos_r2.argmax(axis=0)
    columns = np.arange(surface.oos_r2.shape[1])
    best = surface.oos_r2[best_rows, columns]
    lower = best - surface.oos_r2_se[best_rows, columns]
    return pd.DataFrame(
        {"n_factors": surface.n_nonzero, "oos_r2": best, "oos_r2_minus_1se": lower}
    )


def share_of_max(curve, n_factors):
    """OOS R^2 of the best ``n_factors`` model as a share of the maximum over n."""
    row = curve.loc[curve["n_factors"] == n_factors, "oos_r2"]
    if row.empty:
        raise ValueError(f"No model with {n_factors} factors on the sparsity grid.")
    return float(row.iloc[0] / curve["oos_r2"].max())


# --------------------------------------------------------------------------
# Comparisons with the paper
# --------------------------------------------------------------------------
def compare_table_1b(estimate, tol: Tolerances = REFERENCE):
    """Compare PC coefficients and |t| with the published Table 1(b).

    Coefficients are compared in absolute value (PC signs are not identified).
    Returns ``(rows, top_overlap)`` where ``top_overlap`` counts how many of the
    paper's 11 listed PCs are among our 11 largest-|t| PCs.
    """
    ours = estimate.coefficients.set_index("portfolio")
    rows = []
    for pc, paper_b, paper_t in TABLE_1B:
        row = ours.loc[f"PC{pc}"]
        rows.append(
            {
                "pc": pc,
                "b_paper": paper_b,
                "b_ours": float(row["coefficient"]),
                "abs_b_error": abs(abs(float(row["coefficient"])) - abs(paper_b)),
                "abs_t_paper": paper_t,
                "abs_t_ours": float(row["abs_t"]),
                "abs_t_error": abs(float(row["abs_t"]) - paper_t),
                "sign_matches": bool(np.sign(row["coefficient"]) == np.sign(paper_b)),
            }
        )
    frame = pd.DataFrame(rows)
    frame["within_tolerance"] = (frame["abs_b_error"] <= tol.coef_abs) & (
        frame["abs_t_error"] <= tol.tstat_abs
    )
    top = set(estimate.coefficients.head(len(TABLE_1B))["portfolio"])
    overlap = len({f"PC{pc}" for pc, _, _ in TABLE_1B} & top)
    return frame, overlap


def figure_checks(path: ShrinkagePath, tol: Tolerances = REFERENCE):
    """Compare each published figure statement with ours; one row per statement."""
    cv = path.raw.cv
    raw_curve = sparsity_curve(path.raw_surface)
    pc_curve = sparsity_curve(path.pc_surface)
    kappa_error = abs(np.log(path.raw.kappa) - np.log(OPTIMAL_KAPPA[KAPPA_KEY]))
    paper_two_pc = FIGURE_VALUES["fig4b_two_pc_share_of_max"]
    two_pc = share_of_max(pc_curve, 2)
    ten_pc = share_of_max(pc_curve, 10)
    ten_raw = share_of_max(raw_curve, 10)
    ps_max = float(path.ps_oos_r2.max())
    first_four = path.pc_selection_order[:N_FIRST_SELECTED]
    paper_four = PC_SELECTION_ORDER_50_ANOMALIES

    def row(name, paper, ours, rule, passed, preregistered=True):
        return {
            "statement": name, "paper": paper, "ours": ours, "rule": rule,
            "passed": bool(passed), "preregistered": bool(preregistered),
        }

    return pd.DataFrame(
        [
            row("Optimal kappa (Fig. 4a)", OPTIMAL_KAPPA[KAPPA_KEY], path.raw.kappa,
                f"|log ratio| <= {tol.log_kappa_abs:.3f}", kappa_error <= tol.log_kappa_abs),
            row("Peak OOS R2 of L2 model (Fig. 4a)", FIGURE_VALUES["fig4a_peak_oos_r2"],
                float(cv.oos_r2.max()), f"abs diff <= {tol.oos_r2_abs}",
                abs(cv.oos_r2.max() - FIGURE_VALUES["fig4a_peak_oos_r2"]) <= tol.oos_r2_abs),
            row("Best level-shrinkage OOS R2 is below 5% (Fig. 4a)",
                FIGURE_VALUES["fig4a_ps_level_shrinkage_max_oos_r2"], ps_max,
                f"<= paper bound + {tol.oos_r2_abs}",
                ps_max <= FIGURE_VALUES["fig4a_ps_level_shrinkage_max_oos_r2"] + tol.oos_r2_abs),
            row("Level shrinkage falls well short of the L2 model (Fig. 4a) [supplementary]", np.nan,
                ps_max / float(cv.oos_r2.max()), "ratio < 0.5", ps_max < 0.5 * cv.oos_r2.max(),
                preregistered=False),
            row("Two-PC SDF share of maximal OOS R2 (Fig. 4b)", paper_two_pc, two_pc,
                f"abs diff <= {tol.sparsity_share_abs}", abs(two_pc - paper_two_pc) <= tol.sparsity_share_abs),
            row("Ten-PC SDF is nearly maximal (Fig. 4b)", np.nan, ten_pc,
                f"share >= {tol.near_max_share_min}", ten_pc >= tol.near_max_share_min),
            row("Ten raw factors reach less than a third of the maximum (Fig. 4b)", 1 / 3,
                ten_raw, "share < 1/3", ten_raw < 1 / 3),
            row("First four PCs selected, in the paper's exact order (PC1, PC4, PC2, PC9)",
                str(paper_four), str(first_four), "same order", first_four == paper_four),
            row("First four PCs selected, same four PCs as a set [supplementary, not pre-set]",
                str(sorted(paper_four)), str(sorted(first_four)), "same set",
                set(first_four) == set(paper_four), preregistered=False),
        ]
    )


def selection_order_note(path: ShrinkagePath):
    """Describe whether the exact order of the first selected PCs matches the paper."""
    ours = path.pc_selection_order[:N_FIRST_SELECTED]
    paper = PC_SELECTION_ORDER_50_ANOMALIES
    if ours == paper:
        return f"Exact order matches the paper: {ours}."
    return (
        f"Exact order differs: paper {paper}, ours {ours}. The set of four PCs is the "
        f"same; this is recorded as a known gap, not a pass of the order."
    )


# --------------------------------------------------------------------------
# Outputs
# --------------------------------------------------------------------------
def _tex(text):
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def table_1b_tex(rows, overlap):
    """LaTeX comparison table for Table 1(b) with a takeaway caption."""
    n_ok = int(rows["within_tolerance"].sum())
    signs = int(rows["sign_matches"].sum())
    caption = (
        f"Table 1(b) replication on the authors' portfolios: coefficient ($b$) and $|t|$ "
        f"for the 11 largest principal components. {n_ok} of {len(rows)} rows are within "
        f"the pre-set tolerance in absolute value, and {overlap} of the paper's 11 PCs are "
        f"among our 11 largest. Coefficient signs match for {signs} of {len(rows)} PCs; the "
        f"sign of a PC coefficient depends on the eigenvector's orientation and is not enforced."
    )
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}",
        "\\label{tab:replication_1b}", "\\begin{tabular}{lrrrrrr}", "\\toprule",
        "PC & $b$ paper & $b$ ours & $|t|$ paper & $|t|$ ours & Within tol. & Sign \\\\", "\\midrule",
    ]
    for _, r in rows.iterrows():
        lines.append(
            f"{int(r['pc'])} & {r['b_paper']:.2f} & {r['b_ours']:.2f} & {r['abs_t_paper']:.2f} & "
            f"{r['abs_t_ours']:.2f} & {'Yes' if r['within_tolerance'] else 'No'} & "
            f"{'Match' if r['sign_matches'] else 'Differs'} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def figure_checks_tex(checks, note):
    """LaTeX table of the figure-statement comparisons with a takeaway caption.

    The caption counts only the pre-registered criteria; supplementary rows are
    shown but marked, and not counted.
    """
    pre = checks[checks["preregistered"]]
    caption = (
        f"Published statements about the shrinkage path versus our results on the authors' "
        f"portfolios: {int(pre['passed'].sum())} of {len(pre)} pre-set criteria hold. "
        f"Rows marked with a dagger are supplementary (not fixed in advance) and are not counted. {note}"
    )
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{_tex_caption(caption)}}}",
        "\\label{tab:replication_figures}", "\\begin{tabular}{p{6.2cm}rrl}", "\\toprule",
        "Statement & Paper & Ours & Result \\\\", "\\midrule",
    ]
    for _, r in checks.iterrows():
        paper = "" if (isinstance(r["paper"], float) and np.isnan(r["paper"])) else (
            f"{r['paper']:.3f}" if isinstance(r["paper"], (int, float)) else _tex(str(r["paper"]))
        )
        ours = f"{r['ours']:.3f}" if isinstance(r["ours"], (int, float, np.floating)) else _tex(str(r["ours"]))
        mark = "" if r["preregistered"] else "$^\\dagger$"
        lines.append(
            f"{_tex(r['statement'])}{mark} & {paper} & {ours} & {'Pass' if r['passed'] else 'Fail'} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def level_shrinkage_note(path: ShrinkagePath):
    """Say plainly how the level-shrinkage peak compares with the paper's 5% bound."""
    peak = float(path.ps_oos_r2.max())
    bound = FIGURE_VALUES["fig4a_ps_level_shrinkage_max_oos_r2"]
    if peak <= bound:
        return f"Level shrinkage peaks at {peak:.3f}, below the paper's {bound:.0%} bound."
    return (
        f"Level shrinkage peaks at {peak:.3f}, slightly ABOVE the paper's {bound:.0%} bound; "
        f"it passes only through the {REFERENCE.oos_r2_abs} figure-reading tolerance."
    )


def _tex_caption(text):
    """Escape characters that break LaTeX captions (percent signs, underscores)."""
    return text.replace("%", "\\%").replace("_", "\\_")


def _plot_figures(path, output_dir, prefix=""):
    """Write Figs. 3, 4a, 4b and the OOS Sharpe figure; ``prefix`` keeps other runs (the update) apart."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    k = path.kappas
    cv = path.raw.cv

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, surface, title in [
        (axes[0], path.raw_surface, "(a) Raw 50 anomaly portfolios"),
        (axes[1], path.pc_surface, "(b) PCs of 50 anomaly portfolios"),
    ]:
        levels = np.linspace(-0.1, max(0.25, surface.oos_r2.max()), 26)
        cs = ax.contourf(k, surface.n_nonzero, surface.oos_r2.T.clip(-0.1), levels=levels, cmap="viridis")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(r"Prior root expected $SR^2$, $\kappa$")
        ax.set_title(title)
    axes[0].set_ylabel("Number of nonzero SDF coefficients")
    fig.colorbar(cs, ax=axes, label="OOS cross-sectional $R^2$")
    fig.savefig(output_dir / f"{prefix}fig3_dual_penalty_oos_r2.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(k, cv.is_r2, "--", label="In-sample")
    ax.plot(k, cv.oos_r2, "-", label="OOS CV")
    ax.plot(k, cv.oos_r2 - cv.oos_r2_se, ":", color="tab:orange", label="OOS CV $\\pm$ 1 s.e.")
    ax.plot(k, cv.oos_r2 + cv.oos_r2_se, ":", color="tab:orange")
    ax.plot(k, path.ps_oos_r2, "-.", label="P&S level shrinkage")
    ax.set_xscale("log")
    ax.set_ylim(-0.05, 0.45)
    ax.set_xlabel(r"Prior root expected $SR^2$, $\kappa$")
    ax.set_ylabel("Cross-sectional $R^2$")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / f"{prefix}fig4a_l2_model_selection.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    for surface, label, color in [(path.raw_surface, "Raw portfolios", "tab:blue"),
                                  (path.pc_surface, "PCs", "tab:red")]:
        curve = sparsity_curve(surface)
        ax.plot(curve["n_factors"], curve["oos_r2"], color=color, label=label)
        ax.plot(curve["n_factors"], curve["oos_r2_minus_1se"], ":", color=color, label=f"{label}: OOS R$^2$ $-$ 1 s.e.")
    ax.set_xscale("log")
    ax.set_xlabel("Number of factors in the SDF")
    ax.set_ylabel("Maximum OOS cross-sectional $R^2$")
    ax.legend(loc="center right", fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / f"{prefix}fig4b_sparsity.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(k, cv.oos_sharpe)
    ax.axvline(path.raw.kappa, color="k", linestyle="--", linewidth=0.8)
    ax.set_xscale("log")
    ax.set_xlabel(r"Prior root expected $SR^2$, $\kappa$")
    ax.set_ylabel("OOS Sharpe ratio of the SDF-implied MVE portfolio")
    fig.tight_layout()
    fig.savefig(output_dir / f"{prefix}fig_oos_sharpe_l2.png", dpi=200)
    plt.close(fig)


def build_replication_outputs(table, output_dir=OUTPUT_DIR, tol: Tolerances = REFERENCE):
    """Run the replication and write tables, figures, and captions to ``output_dir``.

    Returns ``(path, table_1b_rows, checks)``.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = run_replication(table)
    rows, overlap = compare_table_1b(path.pcs, tol)
    checks = figure_checks(path, tol)
    note = selection_order_note(path) + " " + level_shrinkage_note(path)

    rows.to_csv(output_dir / "table_1b_replication.csv", index=False)
    (output_dir / "table_1b_replication.tex").write_text(table_1b_tex(rows, overlap))
    checks.to_csv(output_dir / "replication_figure_checks.csv", index=False)
    (output_dir / "replication_figure_checks.tex").write_text(figure_checks_tex(checks, note))
    pd.DataFrame({"kappa": path.kappas, "oos_r2": path.raw.cv.oos_r2, "oos_r2_se": path.raw.cv.oos_r2_se,
                  "is_r2": path.raw.cv.is_r2, "oos_sharpe": path.raw.cv.oos_sharpe,
                  "ps_oos_r2": path.ps_oos_r2}).to_csv(output_dir / "shrinkage_path_l2.csv", index=False)
    _plot_figures(path, output_dir)
    return path, rows, checks


def default_reference_csv(data_dir=None):
    """Path of the authors' daily 50-portfolio CSV (``_data/kozak`` or ``_data``)."""
    data_dir = Path(data_dir if data_dir is not None else config("DATA_DIR"))
    name = "managed_portfolios_anom_d_50.csv"
    for candidate in (data_dir / "kozak" / name, data_dir / name):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"{name} not found under {data_dir}; run `doit pull:kozak`.")


if __name__ == "__main__":
    from reference_portfolios import load_author_anomaly_portfolios
    from returns_table import from_date_column

    reference = from_date_column(load_author_anomaly_portfolios(default_reference_csv()))
    _, table_1b_rows, figure_rows = build_replication_outputs(reference)
    print(figure_rows.to_string(index=False))
    print(f"Table 1(b): {int(table_1b_rows['within_tolerance'].sum())}/{len(table_1b_rows)} rows within tolerance")
