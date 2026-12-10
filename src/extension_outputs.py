"""Tables, figure and summary text for the extension (fixed vs rolling shrinkage).

Runs the walk-forward engine (``walk_forward.py``) on the own-build returns
table under the frozen design (``extension_spec.py``), evaluates it with the
pre-registered metrics and win rule (``evaluate_extension.py``), and writes to
``_output/``:

- ``extension_metrics.tex``: out-of-sample R^2 and Sharpe for each arm and
  window, the verdict of the win rule, and the bootstrap range of the
  rolling-minus-fixed difference; the caption is generated from the numbers.
- ``extension_metrics.parquet``: the same metrics as a dataframe.
- ``extension_kappa_path.png`` / ``.html`` / ``.parquet``: kappa chosen each
  month by the rolling arm against the fixed kappa and the kappa implied by the
  fixed-gamma arm.
- ``extension_summary.txt``: a few sentences, generated from the numbers, that
  say what the extension found.
- ``extension_metrics_35.tex`` / ``.parquet``: the same comparison on the 35
  anomalies built before the switch to all 50 (issue #61), as a sensitivity
  check. The 35 are taken from the 50-anomaly table, so only the portfolio set
  differs.

No look-ahead in the scaling. The own-build table scales each portfolio to the
market's volatility over the paper's sample (1973-2017), which overlaps the
extension's out-of-sample period. Before the walk-forward, every portfolio is
rescaled to the market's volatility over data through ``baseline_train_end``
only. Each portfolio in the table is a constant multiple of its raw return, so
this is identical to scaling the raw returns over that window.

Input checks (fail loudly rather than silently change the sample):

- the table must hold exactly ``spec.n_portfolios`` portfolios (50, issue #61);
- no portfolio or market return may be missing. The engine would drop such
  dates; here they are an error, so a data problem cannot shrink the sample
  unnoticed.

Coverage gaps are reported, not hidden: a portfolio with no variation in an
evaluation window (for example a characteristic that cannot be computed in the
last year because a source ends early) is named in the caption and the summary.
"""

import dataclasses
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import evaluate_extension as ev
import walk_forward as wf
from calc_compustat_characteristics import IMPLEMENTED as _COMPUSTAT_ANNUAL
from calc_price_characteristics import IMPLEMENTED as _CRSP_ONLY
from extension_spec import EXTENSION
from returns_table import MARKET_COLUMN, portfolio_columns

# The 35 anomalies built before the switch to all 50 (issue #61): the CRSP-only
# and the Compustat-annual characteristics. Taken from the modules that define
# them, so the list cannot drift from what was built.
SENSITIVITY_35 = tuple(_CRSP_ONLY) + tuple(_COMPUSTAT_ANNUAL)

WINDOW_LABELS = {"covid": "COVID-19", "pre_covid": "Pre-COVID", "post_covid": "Post-COVID"}
ARM_LABELS = {"rolling": "Rolling $\\kappa$", "fixed_kappa": "Fixed $\\kappa$", "fixed_gamma": "Fixed $\\gamma$"}


def rescale_through(table, end):
    """Rescale every portfolio to the market's volatility over dates up to ``end``.

    Only the portfolio columns change; the market and other columns are kept.
    """
    table = table.copy()
    names = portfolio_columns(table)
    window = table.index <= pd.Timestamp(end)
    if window.sum() < 2:
        raise ValueError("Too few rows to compute scale factors before the training end.")
    stds = table.loc[window, names].std()
    if (stds <= 0).any() or stds.isna().any():
        raise ValueError(f"Portfolios with no variation before {end}: {list(stds[(stds <= 0) | stds.isna()].index)}")
    table[names] = table[names] * (table.loc[window, MARKET_COLUMN].std() / stds)
    return table


def check_inputs(table, spec=EXTENSION):
    """Raise ValueError unless ``table`` has ``spec.n_portfolios`` portfolios and no missing returns."""
    names = portfolio_columns(table)
    if len(names) != spec.n_portfolios:
        raise ValueError(f"Expected {spec.n_portfolios} portfolios, found {len(names)}.")
    missing = table[[MARKET_COLUMN, *names]].isna()
    if missing.to_numpy().any():
        bad_dates = table.index[missing.any(axis=1)]
        bad_columns = list(missing.columns[missing.any(axis=0)])
        raise ValueError(
            f"{int(missing.to_numpy().sum())} missing returns on {len(bad_dates)} dates "
            f"({bad_dates[0]:%Y-%m-%d} to {bad_dates[-1]:%Y-%m-%d}) in {bad_columns[:5]}"
            f"{' and more' if len(bad_columns) > 5 else ''}."
        )


def coverage_gaps(table, spec=EXTENSION, tolerance=1e-12):
    """Months of the out-of-sample period in which a portfolio has no variation.

    Returns ``{anomaly: [(first_month, last_month), ...]}`` with each run of
    consecutive flat months as one ``"YYYY-MM"`` range. The check is monthly
    because a gap can start partway through a year: a characteristic that
    cannot be computed once a data source ends leaves its portfolio flat (all
    weights zero) from that month on.
    """
    names = portfolio_columns(table)
    later = table.loc[table.index > pd.Timestamp(spec.baseline_train_end), names]
    if later.empty:
        return {}
    months = later.index.to_period("M")
    # a month with a single trading day has no standard deviation; treat it as covered
    flat = (later.groupby(months).std() <= tolerance) & (later.groupby(months).count() > 1)
    gaps = {}
    for name in names:
        flat_months = list(flat.index[flat[name]])
        if not flat_months:
            continue
        runs, start, prev = [], flat_months[0], flat_months[0]
        for month in flat_months[1:]:
            if month != prev + 1:
                runs.append((str(start), str(prev)))
                start = month
            prev = month
        runs.append((str(start), str(prev)))
        gaps[name[2:]] = runs
    return gaps


def _gap_text(gaps):
    """Sentence naming portfolios without coverage in some out-of-sample months, or ''."""
    if not gaps:
        return ""

    def span(first, last):
        return first if first == last else f"{first} to {last}"

    parts = [f"{name} ({', '.join(span(a, b) for a, b in runs)})" for name, runs in gaps.items()]
    return (
        "Portfolios with no variation, because the characteristic cannot be computed there, "
        "contribute nothing in those months: " + "; ".join(parts) + "."
    )


def _year_range(spec, window):
    start, end = ev.windows(spec)[window]
    return f"{start:%Y}--{end:%Y}"


def run_extension(table, spec=EXTENSION):
    """Walk-forward, metrics, verdicts and bootstrap on ``table`` (checked, then rescaled)."""
    check_inputs(table, spec)
    scaled = rescale_through(table, spec.baseline_train_end)
    result = wf.walk_forward(scaled, spec)
    metrics = ev.evaluate(result, spec)
    verdicts = pd.concat(
        [ev.verdicts(metrics, reference="fixed_kappa"), ev.verdicts(metrics, reference="fixed_gamma")],
        ignore_index=True,
    )
    bootstrap = pd.DataFrame([ev.bootstrap_differences(result, w, spec) for w in ev.windows(spec)])
    return result, metrics, verdicts, bootstrap


def metrics_tex(metrics, verdicts, bootstrap, spec=EXTENSION, gaps=None, title="Extension", label="tab:extension"):
    """LaTeX table of R^2 and Sharpe by window and arm, with the verdict and bootstrap range."""
    main = verdicts[verdicts["reference"] == "fixed_kappa"].set_index("window")
    boot = bootstrap.set_index("window")
    wins = [w for w in main.index if main.loc[w, "verdict"].endswith("better")]
    win_text = (
        "the rolling arm wins no window" if not wins
        else "the rolling arm wins " + ", ".join(f"the {WINDOW_LABELS[w]} window" for w in wins)
    )
    covid = main.loc["covid"]
    caption = (
        f"{title}: out-of-sample cross-sectional $R^2$ and annualized Sharpe ratio of the SDF portfolio for "
        "each arm and evaluation window, on the own-build portfolios. The rolling arm re-chooses $\\kappa$ every "
        "month; the fixed arm holds the $\\kappa$ chosen on data through "
        f"{spec.baseline_train_end:%Y}. Under the pre-registered rule (rolling must be better on both metrics), "
        f"{win_text}. In the COVID-19 window the rolling arm's $R^2$ is "
        f"{'higher' if covid['r2_diff'] > 0 else 'lower'} by {abs(covid['r2_diff']):.3f} and its Sharpe ratio "
        f"{'higher' if covid['sharpe_diff'] > 0 else 'lower'} by {abs(covid['sharpe_diff']):.3f}. The last two "
        "columns give the 5th to 95th percentile of the rolling-minus-fixed difference across block-bootstrap "
        "draws: a range that includes zero means the gap could be noise. "
        + _gap_text(gaps or {})
    ).strip()
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
        "\\begin{tabular}{llrrlrr}", "\\toprule",
        " & & & & & \\multicolumn{2}{c}{Bootstrap range, rolling $-$ fixed} \\\\",
        "Window & Arm & $R^2$ & Sharpe & Verdict vs fixed $\\kappa$ & $R^2$ & Sharpe \\\\", "\\midrule",
    ]
    for window in ev.windows(spec):
        group = metrics[metrics["window"] == window].set_index("arm")
        for i, arm in enumerate(wf.ARMS):
            if arm not in group.index:
                continue
            first = i == 0
            label = f"{WINDOW_LABELS[window]} ({_year_range(spec, window)})" if first else ""
            verdict = main.loc[window, "verdict"] if first else ""
            b = boot.loc[window]
            r2_range = f"{b['r2_diff_p05']:.3f} to {b['r2_diff_p95']:.3f}" if first else ""
            sr_range = f"{b['sharpe_diff_p05']:.3f} to {b['sharpe_diff_p95']:.3f}" if first else ""
            lines.append(
                f"{label} & {ARM_LABELS[arm]} & {group.loc[arm, 'oos_r2']:.3f} & {group.loc[arm, 'oos_sharpe']:.3f} & "
                f"{verdict} & {r2_range} & {sr_range} \\\\"
            )
        lines.append("\\addlinespace")
    lines[-1] = "\\bottomrule"
    lines += ["\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def kappa_path_figure(path, output_png, spec=EXTENSION):
    """Plot the rolling arm's kappa each month against the two fixed arms."""
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.step(path.index, path["rolling_kappa"], where="post", label="Rolling: re-chosen each month")
    ax.plot(path.index, path["fixed_kappa_kappa"], linestyle="--", label="Fixed kappa")
    if "fixed_gamma_kappa" in path:
        ax.plot(path.index, path["fixed_gamma_kappa"], linestyle=":", label="Kappa implied by fixed gamma")
    start, end = ev.windows(spec)["covid"]
    ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color="grey", alpha=0.15, label="COVID-19 window")
    ax.set_ylabel("kappa")
    ax.legend(frameon=False, loc="best")
    fig.tight_layout()
    fig.savefig(output_png, dpi=200)
    plt.close(fig)


def summary_text(metrics, verdicts, bootstrap, path, spec=EXTENSION, gaps=None):
    """A few sentences, generated from the numbers, on what the extension found."""
    main = verdicts[verdicts["reference"] == "fixed_kappa"].set_index("window")
    robust = verdicts[verdicts["reference"] == "fixed_gamma"].set_index("window")
    boot = bootstrap.set_index("window")
    parts = [
        (
            f"The rolling arm's kappa averages {path['rolling_kappa'].mean():.2f} over the "
            f"{len(path)} monthly re-estimations (range {path['rolling_kappa'].min():.2f} to "
            f"{path['rolling_kappa'].max():.2f}), against a fixed kappa of {path['fixed_kappa_kappa'].iloc[0]:.2f}."
        )
    ]
    for window in ev.windows(spec):
        v, b = main.loc[window], boot.loc[window]
        noise = (b["r2_diff_p05"] < 0 < b["r2_diff_p95"]) and (b["sharpe_diff_p05"] < 0 < b["sharpe_diff_p95"])
        parts.append(
            f"In the {WINDOW_LABELS[window]} window ({_year_range(spec, window).replace('--', '-')}) the verdict is "
            f"\"{v['verdict']}\": rolling minus fixed is {v['r2_diff']:+.3f} in R$^2$ and {v['sharpe_diff']:+.3f} in "
            f"Sharpe ratio{'; the bootstrap ranges of both differences include zero' if noise else ''}."
        )
    same = all(main.loc[w, "verdict"] == robust.loc[w, "verdict"] for w in main.index)
    parts.append(
        "Against the fixed-gamma robustness arm the verdicts are "
        + ("the same in every window." if same else "different in at least one window.")
    )
    gap = _gap_text(gaps or {})
    if gap:
        parts.append(gap)
    return " ".join(parts)


def build_extension_outputs(table, output_dir, spec=EXTENSION):
    """Run the extension and write every output file to ``output_dir``."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    result, metrics, verdicts, bootstrap = run_extension(table, spec)
    gaps = coverage_gaps(table, spec)
    metrics.to_parquet(output_dir / "extension_metrics.parquet", index=False)
    (output_dir / "extension_metrics.tex").write_text(metrics_tex(metrics, verdicts, bootstrap, spec, gaps))
    path = result.path
    path.reset_index().to_parquet(output_dir / "extension_kappa_path.parquet", index=False)
    kappa_path_figure(path, output_dir / "extension_kappa_path.png", spec)
    _png_page(output_dir / "extension_kappa_path.png", output_dir / "extension_kappa_path.html")
    summary = summary_text(metrics, verdicts, bootstrap, path, spec, gaps)
    (output_dir / "extension_summary.txt").write_text(summary + "\n")
    return metrics, verdicts, bootstrap, path, summary


def subset_table(table, anomalies):
    """The returns table restricted to ``anomalies`` (plus the market and other non-portfolio columns)."""
    wanted = [f"r_{name}" for name in anomalies]
    missing = [c for c in wanted if c not in table.columns]
    if missing:
        raise ValueError(f"The returns table lacks {len(missing)} of the requested portfolios: {missing[:5]}")
    others = [c for c in table.columns if c not in portfolio_columns(table)]
    return table[others + wanted]


def build_sensitivity_35(table, output_dir, spec=EXTENSION, anomalies=SENSITIVITY_35):
    """Run the extension on the 35 anomalies built before the switch to 50, and write its table."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    sub = subset_table(table, anomalies)
    spec_35 = dataclasses.replace(spec, n_portfolios=len(anomalies))
    _, metrics, verdicts, bootstrap = run_extension(sub, spec_35)
    gaps = coverage_gaps(sub, spec_35)
    title = (
        f"Sensitivity check on the {len(anomalies)} anomalies built before the switch to all "
        f"{spec.n_portfolios} (issue \\#61)"
    )
    metrics.to_parquet(output_dir / "extension_metrics_35.parquet", index=False)
    (output_dir / "extension_metrics_35.tex").write_text(
        metrics_tex(metrics, verdicts, bootstrap, spec_35, gaps, title=title, label="tab:extension_35")
    )
    return metrics, verdicts, bootstrap


def _png_page(png, html):
    """A minimal HTML page that embeds the figure, for the ChartBook site."""
    from base64 import b64encode

    encoded = b64encode(Path(png).read_bytes()).decode("ascii")
    Path(html).write_text(
        f'<!doctype html><img alt="{Path(png).stem}" src="data:image/png;base64,{encoded}" style="max-width:100%">',
        encoding="utf-8",
    )


if __name__ == "__main__":
    plt.switch_backend("Agg")
    from returns_table import load_returns_table, returns_table_path
    from settings import config

    data_dir = Path(config("DATA_DIR"))
    own = load_returns_table(returns_table_path("anom50", "own", "daily", data_dir=data_dir))
    out = build_extension_outputs(own, Path(config("OUTPUT_DIR")))
    build_sensitivity_35(own, Path(config("OUTPUT_DIR")))
    print(out[0].round(3).to_string(index=False))
    print(out[1].round(3).to_string(index=False))
    print(out[4])
