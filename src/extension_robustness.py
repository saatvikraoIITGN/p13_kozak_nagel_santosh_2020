"""Robustness of the extension: which conclusions survive which variation (issue #59).

The main comparison (``extension_outputs.py``) is run under the frozen design in
``extension_spec.py``. Here the same engine is re-run with ONE thing changed at
a time. The list of variants below was written before any variant was run, and
is not edited after seeing results.

Variants (each vs the baseline spec: expanding window, monthly re-estimation,
all 50 portfolios, fixed arm holds kappa):

- ``window_5y``, ``window_10y``: a fixed-length rolling training window instead
  of the expanding one.
- ``reestimate_quarterly``, ``reestimate_annual``: re-estimate every 3 / 12 months.
- ``well_matched_only``: only the anomalies whose correlation with the authors'
  posted portfolio is at least ``VALIDATION.posted_portfolio_corr_min`` (0.80),
  as listed in ``anomaly50_validation.csv``.
- The gamma-fixed arm is already part of every run (verdicts "vs fixed gamma").

Not done: principal components in place of raw portfolios (the issue says "if
time allows"). It is not run and nothing is claimed about it.

For each variant and window the table gives the rolling arm's R^2 and Sharpe,
the differences to the fixed-kappa and fixed-gamma arms, and the pre-registered
verdict. ``robustness_summary`` then counts, per window, in how many variants
rolling beats each fixed arm under that rule.
"""

import dataclasses
from pathlib import Path

import pandas as pd

import evaluate_extension as ev
import extension_outputs as eo
from extension_spec import EXTENSION
from validation_tolerances import VALIDATION

WINDOW_MONTHS = {"window_5y": 60, "window_10y": 120}
REESTIMATION_MONTHS = {"reestimate_quarterly": 3, "reestimate_annual": 12}
VARIANT_NAMES = ("baseline", *WINDOW_MONTHS, *REESTIMATION_MONTHS, "well_matched_only")


def well_matched(validation, minimum=VALIDATION.posted_portfolio_corr_min):
    """Anomalies whose correlation with the authors' posted portfolio is at least ``minimum``.

    ``validation`` is the table written by ``validate_anomaly50`` (index: anomaly,
    column ``correlation``).
    """
    return [str(name) for name in validation.index[validation["correlation"] >= minimum]]


def variant_spec(name, spec=EXTENSION):
    """The spec for a variant (portfolio-set variants change only the table, not the spec)."""
    if name in ("baseline", "well_matched_only"):
        return spec
    if name in WINDOW_MONTHS:
        return dataclasses.replace(spec, window_type="rolling", rolling_window_months=WINDOW_MONTHS[name])
    if name in REESTIMATION_MONTHS:
        return dataclasses.replace(spec, reestimation_months=REESTIMATION_MONTHS[name])
    raise ValueError(f"Unknown variant {name!r}; choose from {VARIANT_NAMES}.")


def run_variants(table, validation=None, spec=EXTENSION, names=VARIANT_NAMES):
    """Run each variant and return one row per variant, window and reference arm.

    ``validation`` (see :func:`well_matched`) is needed for ``well_matched_only``.
    """
    rows = []
    for name in names:
        var_spec = variant_spec(name, spec)
        sub = table
        if name == "well_matched_only":
            if validation is None:
                raise ValueError("well_matched_only needs the anomaly validation table.")
            keep = well_matched(validation)
            if len(keep) < 2:
                raise ValueError("Fewer than two well-matched anomalies.")
            sub = eo.subset_table(table, keep)
            var_spec = dataclasses.replace(var_spec, n_portfolios=len(keep))
        _, metrics, verdicts, _ = eo.run_extension(sub, var_spec)
        rolling = metrics[metrics["arm"] == "rolling"].set_index("window")
        for _, v in verdicts.iterrows():
            rows.append(
                {
                    "variant": name,
                    "n_portfolios": var_spec.n_portfolios,
                    "window": v["window"],
                    "reference": v["reference"],
                    "rolling_r2": rolling.loc[v["window"], "oos_r2"],
                    "rolling_sharpe": rolling.loc[v["window"], "oos_sharpe"],
                    "r2_diff": v["r2_diff"],
                    "sharpe_diff": v["sharpe_diff"],
                    "rolling_better": v["verdict"].endswith("better"),
                }
            )
    return pd.DataFrame(rows)


def robustness_summary(results):
    """Per window and reference arm: in how many variants rolling wins under the pre-registered rule."""
    grouped = results.groupby(["reference", "window"], sort=False)["rolling_better"]
    out = grouped.agg(variants_rolling_better="sum", variants="count").reset_index()
    out["variants_rolling_better"] = out["variants_rolling_better"].astype(int)
    return out


def summary_text(results):
    """Generated sentences on which conclusions survive which variation."""
    main = results[results["reference"] == "fixed_kappa"]
    summary = robustness_summary(results)
    summary = summary[summary["reference"] == "fixed_kappa"].set_index("window")
    parts = []
    for window in ev.windows():
        n, k = int(summary.loc[window, "variants_rolling_better"]), int(summary.loc[window, "variants"])
        parts.append(f"{window.replace('_', '-')}: {n} of {k}")
    baseline = main[main["variant"] == "baseline"].set_index("window")["rolling_better"]
    base_wins = [w for w in baseline.index if baseline[w]]
    flips = main[main["variant"] != "baseline"]
    flipped = sorted({(r.variant, r.window) for r in flips.itertuples() if r.rolling_better != bool(baseline[r.window])})
    text = (
        "Robustness (rolling vs fixed kappa; rolling must be better on both metrics): number of variants, "
        "including the baseline, in which rolling wins each window: " + "; ".join(parts) + ". "
        + ("In the baseline rolling wins: " + ", ".join(w.replace("_", "-") for w in base_wins) + ". " if base_wins else "In the baseline rolling wins no window. ")
    )
    if flipped:
        text += "Variants that change a baseline verdict: " + "; ".join(f"{v} in {w.replace('_', '-')}" for v, w in flipped) + "."
    else:
        text += "No variant changes a baseline verdict."
    return text


def robustness_tex(results):
    """LaTeX table: rolling-minus-fixed-kappa differences and verdict per variant and window."""
    main = results[results["reference"] == "fixed_kappa"]
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small",
        "\\caption{Robustness of the extension: rolling minus fixed $\\kappa$ in out-of-sample $R^2$ and Sharpe ratio, "
        "one change at a time from the baseline (expanding window, monthly re-estimation, all anomalies). "
        "``Better'' means higher on both metrics (the pre-registered rule). "
        "Principal components were not tried.}",
        "\\label{tab:extension_robustness}",
        "\\begin{tabular}{llrrl}", "\\toprule",
        "Variant & Window & $\\Delta R^2$ & $\\Delta$ Sharpe & Verdict \\\\", "\\midrule",
    ]
    for variant in main["variant"].unique():
        for i, row in enumerate(main[main["variant"] == variant].itertuples()):
            name = variant.replace("_", " ") if i == 0 else ""
            verdict = "better" if row.rolling_better else "no clear improvement"
            lines.append(f"{name} & {row.window.replace('_', '-')} & {row.r2_diff:+.2f} & {row.sharpe_diff:+.2f} & {verdict} \\\\")
        lines.append("\\addlinespace")
    lines[-1] = "\\bottomrule"
    return "\n".join(lines + ["\\end{tabular}", "\\end{table}", ""])


def build_robustness_outputs(table, validation, output_dir, spec=EXTENSION):
    """Run every variant and write the table, dataframe and summary to ``output_dir``."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results = run_variants(table, validation, spec)
    results.to_parquet(output_dir / "extension_robustness.parquet", index=False)
    (output_dir / "extension_robustness.tex").write_text(robustness_tex(results))
    text = summary_text(results)
    (output_dir / "extension_robustness_summary.txt").write_text(text + "\n")
    return results, text


def main():
    """Load the own-build table and the anomaly validation, then write the outputs."""
    from returns_table import load_returns_table, returns_table_path
    from settings import config

    data_dir, output_dir = config("DATA_DIR"), config("OUTPUT_DIR")
    table = load_returns_table(returns_table_path("anom50", "own", "daily", data_dir=data_dir))
    validation = pd.read_csv(output_dir / "anomaly50_validation.csv", index_col=0)
    _, text = build_robustness_outputs(table, validation, output_dir)
    print(text)


if __name__ == "__main__":
    main()
