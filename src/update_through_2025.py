"""The update: re-estimate the paper's results with data through 2025.

Uses the own-build returns table (all 50 anomaly portfolios, built from CRSP and Compustat
and written by ``extract_base_portfolios:anom50``; not the authors' data) and the daily
Fama-French five factors from WRDS, because the authors' posted data end in 2017. Two exhibits:

- **Table 4, extended.** The estimation sample is unchanged (data through 2004), and
  the withheld sample is split into the paper's 2005-2017 window, the years after it
  (2018-2025), and the whole of 2005-2025, so one can see whether the out-of-sample
  alpha of the MVE portfolio survives now that the original withheld sample is history.
- **Table 1, re-estimated.** The L2 SDF on 1973-2017 and on 1973-2025, with the largest
  coefficients by absolute t-statistic, the cross-validated kappa and the peak
  out-of-sample R^2, to see whether the same anomalies and the same shrinkage still carry
  the SDF.

The text that says whether each result held up is generated from the numbers.
"""

from pathlib import Path

import pandas as pd

import scs_estimator as se
import table_4 as t4
from paper_values import TABLE_4, TABLE_4_BENCHMARKS
from returns_table import complete_cases

TRAIN_END = "2004-12-31"
PERIODS = [
    ("2005-2017 (the paper's withheld sample)", "2005-01-01", "2017-12-31"),
    ("2018-2025 (after the paper)", "2018-01-01", "2025-12-31"),
    ("2005-2025 (whole withheld sample)", "2005-01-01", "2025-12-31"),
]
SAMPLES = [("1973-2017", "1973-11-01", "2017-12-31"), ("1973-2025", "1973-11-01", "2025-12-31")]
T_CRITICAL = 2.0  # |t| above this is called significant (about 5%)


def update_table_4(table, factors, train_end=TRAIN_END, periods=PERIODS):
    """Table 4 alphas for each withheld window: one row per (period, benchmark)."""
    rows = []
    for label, start, end in periods:
        row, details = t4.table_4_row(table, factors, train_end=train_end, test_start=start, test_end=end)
        for benchmark, (alpha, error) in row.items():
            rows.append(
                {"period": label, "benchmark": benchmark, "alpha": alpha, "se": error,
                 "t_stat": alpha / error, "n_days": details["n_test"]}
            )
    return pd.DataFrame(rows)


def re_estimate(table, samples=SAMPLES, n_top=11):
    """L2 SDF on each sample: summary (kappa, peak OOS R^2) and the largest coefficients by |t|."""
    summaries, tops = [], []
    for label, start, end in samples:
        sub = table.loc[(table.index >= pd.Timestamp(start)) & (table.index <= pd.Timestamp(end))]
        estimate = se.estimate_l2_table(sub)
        summaries.append(
            {"sample": label, "days": estimate.n_obs, "kappa": estimate.kappa,
             "peak_oos_r2": float(estimate.cv.oos_r2.max()), "oos_sharpe_at_kappa": float(estimate.cv.oos_sharpe[estimate.cv.best_index])}
        )
        top = estimate.coefficients.head(n_top)
        top = top.assign(sample=label, rank=range(1, len(top) + 1))  # fewer than n_top portfolios is allowed
        tops.append(top[["sample", "rank", "portfolio", "coefficient", "abs_t"]])
    return pd.DataFrame(summaries), pd.concat(tops, ignore_index=True)


def top_factor_overlap(tops, first="1973-2017", second="1973-2025"):
    """How many of the largest factors (by |t|) in the first sample are also among the second's."""
    a = set(tops.loc[tops["sample"] == first, "portfolio"])
    b = set(tops.loc[tops["sample"] == second, "portfolio"])
    return len(a & b), len(a)


def _verdict(alpha, t_stat):
    if alpha > 0 and t_stat > T_CRITICAL:
        return "positive and statistically significant"
    if alpha > 0:
        return "positive but not statistically distinguishable from zero"
    return "not positive"


def _short(label):
    """The leading years of a label, e.g. '2018-2025 (after the paper)' -> '2018-2025'."""
    return label.split(" ")[0]


def update_summary(t4_table, summaries, tops):
    """A few sentences, generated from the numbers, saying whether the results held up.

    The first window in ``t4_table`` is taken to be the paper's, the second the years after it.
    """
    periods = list(dict.fromkeys(t4_table["period"]))
    first, after = periods[0], periods[1]
    capm = t4_table[t4_table["benchmark"] == "CAPM"].set_index("period")
    parts = [
        f"Out of sample against the CAPM, the own-build MVE portfolio earns {capm.loc[first, 'alpha']:.1f}% a year "
        f"(t = {capm.loc[first, 't_stat']:.1f}) in {_short(first)} and {capm.loc[after, 'alpha']:.1f}% "
        f"(t = {capm.loc[after, 't_stat']:.1f}) in {_short(after)}: the post-paper alpha is "
        f"{_verdict(capm.loc[after, 'alpha'], capm.loc[after, 't_stat'])}."
    ]
    for bench in ("FF 6-factor", "PC-sparse"):
        sub = t4_table[t4_table["benchmark"] == bench].set_index("period")
        parts.append(
            f"Against the {bench} benchmark the {_short(after)} alpha is {sub.loc[after, 'alpha']:.1f}% "
            f"(t = {sub.loc[after, 't_stat']:.1f}), {_verdict(sub.loc[after, 'alpha'], sub.loc[after, 't_stat'])}."
        )
    char = t4_table[(t4_table["benchmark"] == "Char.-sparse") & (t4_table["period"] == after)].iloc[0]
    pcs = t4_table[(t4_table["benchmark"] == "PC-sparse") & (t4_table["period"] == after)].iloc[0]
    relation = "smaller" if pcs["alpha"] < char["alpha"] else "not smaller"
    parts.append(
        f"The PC-sparse alpha ({pcs['alpha']:.1f}%) is {relation} than the characteristic-sparse alpha "
        f"({char['alpha']:.1f}%) in {_short(after)}."
    )
    s = summaries.set_index("sample")
    early, late = summaries["sample"].iloc[0], summaries["sample"].iloc[-1]
    overlap, total = top_factor_overlap(tops, early, late)
    parts.append(
        f"Re-estimating on {late} instead of {early} moves the cross-validated kappa from {s.loc[early, 'kappa']:.2f} to "
        f"{s.loc[late, 'kappa']:.2f} and the peak out-of-sample R^2 from {s.loc[early, 'peak_oos_r2']:.2f} to "
        f"{s.loc[late, 'peak_oos_r2']:.2f}; {overlap} of the {total} largest factors by |t| in {early} are still "
        f"among the largest in {late}."
    )
    return " ".join(parts)


def _tex(text):
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def update_table_4_tex(t4_table):
    """LaTeX table of alpha (s.e.) by window and benchmark with a takeaway caption.

    The paper's own row (50 anomaly portfolios, 2005-2017) is quoted from ``paper_values``.
    """
    benchmarks = list(TABLE_4_BENCHMARKS)
    paper = TABLE_4["50 anomaly portfolios"]
    paper_text = ", ".join(f"{paper[b][0]:.2f}" for b in benchmarks)
    caption = (
        "Update of Table 4 on the own-build portfolios (all 50 anomalies, not the authors' data): annualized "
        "out-of-sample alpha (\\%, standard error in parentheses) of the MVE portfolio, with all estimation on data "
        "through 2004, over the paper's withheld window, the years after it, and both together. The paper's own "
        f"2005--2017 row for the 50 anomalies is {paper_text} (CAPM, FF 6-factor, characteristic-sparse, PC-sparse)."
    )
    lines = ["\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", "\\label{tab:update_4}",
             "\\begin{tabular}{lrrrr}", "\\toprule", "Withheld window & " + " & ".join(_tex(b) for b in benchmarks) + " \\\\", "\\midrule"]
    for period in dict.fromkeys(t4_table["period"]):
        sub = t4_table[t4_table["period"] == period].set_index("benchmark")
        cells = " & ".join(f"{sub.loc[b, 'alpha']:.2f} ({sub.loc[b, 'se']:.2f})" for b in benchmarks)
        lines.append(f"{_tex(period)} & {cells} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def update_table_1_tex(summaries, tops):
    """LaTeX table of the largest factors in each sample, with kappa and OOS R^2 in the caption."""
    samples = list(dict.fromkeys(tops["sample"]))
    s = summaries.set_index("sample")
    facts = "; ".join(f"{k}: kappa {s.loc[k, 'kappa']:.2f}, peak OOS R$^2$ {s.loc[k, 'peak_oos_r2']:.2f}" for k in samples)
    overlap, total = top_factor_overlap(tops, samples[0], samples[-1])
    caption = (
        f"Update of Table 1 on the own-build portfolios: the largest L2 SDF coefficients by absolute $t$-statistic in "
        f"each sample ({facts}). {overlap} of the {total} largest factors in {samples[0]} are still among the largest "
        f"in {samples[-1]}."
    )
    lines = ["\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", "\\label{tab:update_1}",
             "\\begin{tabular}{l" + "lrr" * len(samples) + "}", "\\toprule", "Rank & " + " & ".join(f"{_tex(k)} factor & $b$ & $|t|$" for k in samples) + " \\\\", "\\midrule"]
    n = int(tops["rank"].max())
    for rank in range(1, n + 1):
        cells = []
        for k in samples:
            r = tops[(tops["sample"] == k) & (tops["rank"] == rank)].iloc[0]
            cells.append(f"{_tex(r.portfolio[2:])} & {r.coefficient:.2f} & {r.abs_t:.2f}")
        lines.append(f"{rank} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_update_outputs(table, factors, output_dir, periods=PERIODS, samples=SAMPLES):
    """Run the update and write the tables and the generated summary to ``output_dir``."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    table = complete_cases(table, include_market=True)
    t4_table = update_table_4(table, factors, periods=periods)
    summaries, tops = re_estimate(table, samples=samples)
    summary = update_summary(t4_table, summaries, tops)
    t4_table.to_csv(output_dir / "update_table_4.csv", index=False)
    (output_dir / "update_table_4.tex").write_text(update_table_4_tex(t4_table))
    summaries.to_csv(output_dir / "update_table_1_summary.csv", index=False)
    tops.to_csv(output_dir / "update_table_1_top_factors.csv", index=False)
    (output_dir / "update_table_1.tex").write_text(update_table_1_tex(summaries, tops))
    (output_dir / "update_summary.txt").write_text(summary + "\n")
    return t4_table, summaries, tops, summary


if __name__ == "__main__":
    from pull_ff_daily import load_ff5_daily
    from returns_table import load_returns_table, returns_table_path
    from settings import config

    data_dir = Path(config("DATA_DIR"))
    returns = load_returns_table(returns_table_path("anom50", "own", "daily", data_dir=data_dir))
    out = build_update_outputs(returns, load_ff5_daily(data_dir), Path(config("OUTPUT_DIR")))
    print(out[0].round(2).to_string(index=False))
    print(out[1].round(3).to_string(index=False))
    print(out[3])
