"""Result-dependent prose of the update and the extension, generated from the saved outputs.

The report's extension sections must never contradict the tables. So every
sentence that depends on a result is written here, from the files that
`extension_outputs.py` and `extension_robustness.py` (and `update_through_2025.py`) already saved, and the
report only `\\input`s the result (`_output/report_prose.tex`). Nothing is
estimated: the verdicts are recomputed from the saved metrics with the same
function the pipeline uses (`evaluate_extension.verdicts`, the rule in
`extension_spec.py`), and the bootstrap, robustness and coverage sentences are the ones
the pipeline wrote into its summary files.

    uv run python src/report_prose.py        # also run by the doit task `report_prose`
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

import evaluate_extension as ev
from extension_spec import EXTENSION

LABEL = {"covid": "COVID-19", "pre_covid": "pre-COVID", "post_covid": "post-COVID"}
YEARS = {"covid": "2020--2021", "pre_covid": "2015--2019", "post_covid": "2022--2025"}


def to_tex(text: str) -> str:
    """Turn the plain-text summaries into LaTeX (quotes, kappa, gamma, window names)."""
    text = text.replace("R^2", "R$^2$").replace("|t|", "$|t|$")
    text = re.sub(r'"([^"]*)"', r"``\1''", text)
    text = re.sub(r"\bkappa\b", r"$\\kappa$", text)
    text = re.sub(r"\bgamma\b", r"$\\gamma$", text)
    text = re.sub(r"\bpre-covid\b", "pre-COVID", text)
    text = re.sub(r"\bpost-covid\b", "post-COVID", text)
    text = re.sub(r"\bcovid\b", "COVID-19", text)
    text = text.replace("Pre-COVID", "pre-COVID").replace("Post-COVID", "post-COVID")
    for raw, nice in (("reestimate annual", "annual re-estimation"), ("reestimate quarterly", "quarterly re-estimation"),
                      ("window 10y", "the 10-year window"), ("window 5y", "the 5-year window"),
                      ("well matched only", "well-matched anomalies only")):
        text = text.replace(raw, nice)
    return text.replace("%", r"\%").replace("&", r"\&")


def join(items):
    items = list(items)
    if not items:
        return ""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def wins(metrics: pd.DataFrame, reference="fixed_kappa") -> list[str]:
    """Windows in which rolling beats ``reference`` under the pre-registered rule."""
    v = ev.verdicts(metrics, reference=reference)
    return [w for w, verdict in zip(v["window"], v["verdict"]) if verdict.endswith("better")]


def names(windows):
    return join(f"the {LABEL[w]} window" for w in windows)


def gap_sentence(summary: str) -> str:
    """The sentence of the pipeline's own summary that names portfolios without coverage."""
    match = re.search(r"Portfolios with no variation[^.]*\.[^.]*?\)\.?|Portfolios with no variation.*?\.(?=\s|$)", summary)
    return match.group(0) if match else ""


def update_text(output: Path) -> str:
    """The update's generated summary, with TeX-safe characters, plus the pooled-sample result."""
    text = to_tex((output / "update_summary.txt").read_text().strip())
    t4 = pd.read_csv(output / "update_table_4.csv")
    pooled = t4[t4["period"].str.contains("whole")]
    low = float(pooled["t_stat"].min())
    n_sig = int((pooled["t_stat"] > 1.96).sum())
    start, end = pooled["period"].iloc[0].split(" ")[0].split("-")
    if n_sig == len(pooled):
        text += f" Pooling {start}-{end}, the alpha is statistically significant against all {len(pooled)} benchmarks (smallest t = {low:.1f})."
    else:
        text += f" Pooling {start}-{end}, the alpha is statistically significant against {n_sig} of {len(pooled)} benchmarks (smallest t = {low:.1f})."
    return text


def build(output: Path) -> str:
    main = pd.read_parquet(output / "extension_metrics.parquet")
    small = pd.read_parquet(output / "extension_metrics_35.parquet")
    robust = pd.read_parquet(output / "extension_robustness.parquet")
    summary = (output / "extension_summary.txt").read_text().strip()
    robust_summary = (output / "extension_robustness_summary.txt").read_text().strip()

    win_k, win_g, win_35 = wins(main), wins(main, "fixed_gamma"), wins(small)
    n_days = main[main["arm"] == "rolling"].set_index("window")["n_days"]
    n_small = int(robust["n_portfolios"].max())  # the 50; the 35 are reported in their own table

    # ---- results ---------------------------------------------------------------
    if win_k:
        reading = (
            f"Under the pre-registered rule rolling re-estimation beats the fixed $\\kappa$ in {names(win_k)} only; "
            + ("this does not include the COVID-19 window. " if "covid" not in win_k else "this includes the COVID-19 window. ")
        )
    else:
        reading = "Under the pre-registered rule rolling re-estimation beats the fixed $\\kappa$ in no window. "
    reading += (
        "Against the fixed-$\\gamma$ arm rolling wins "
        + (names(win_g) + "." if win_g else "no window.")
    )
    results = to_tex(summary.replace(gap_sentence(summary), "").replace("  ", " ").strip()) + " " + reading

    # ---- robustness and the 35-anomaly sensitivity ----------------------------------
    same35 = win_35 == win_k
    if win_35:
        text35 = f"On the 35 anomalies built before the switch to all 50, rolling wins {names(win_35)}"
    else:
        text35 = "On the 35 anomalies built before the switch to all 50, rolling wins no window"
    text35 += (
        ", the same as in the main run." if same35 else f", against {names(win_k) if win_k else 'no window'} in the main run."
    )
    if not same35:
        text35 += " The conclusion therefore depends on the portfolio set."
    robustness = to_tex(robust_summary.removeprefix("Robustness. ")) + " " + text35

    # ---- limitations -----------------------------------------------------------------
    gap = gap_sentence(summary)
    limits = (
        f"The evaluation windows are short: the COVID-19 window has {int(n_days['covid'])} trading days "
        f"({YEARS['covid']}), the pre-COVID window {int(n_days['pre_covid']):,} and the post-COVID window {int(n_days['post_covid']):,}."
    )
    if gap:
        limits += " " + to_tex(gap)
        if re.findall(r"(\w+) \(\d{4}-\d{2}", gap) == ["betaarb"]:
            limits += " The beta-arbitrage characteristic cannot be computed after the CRSP daily index ends, on 2024-12-31."

    # ---- one-line headlines ----------------------------------------------------------
    covid_win = "covid" in win_k
    robust_k = robust[(robust["reference"] == "fixed_kappa")]
    base = robust_k[robust_k["variant"] == "baseline"].set_index("window")["rolling_better"]
    flips = [(r.variant, r.window) for r in robust_k[robust_k["variant"] != "baseline"].itertuples()
             if bool(r.rolling_better) != bool(base[r.window])]
    nominal = [w for w in win_k if w != "covid"]
    fragile = bool(nominal) and (any(w in nominal for _, w in flips) or set(win_g) != set(win_k))
    headline = (
        "the pre-registered rule finds " + ("rolling better" if covid_win else "no clear improvement") + " during COVID-19"
    )
    if nominal:
        headline += f", and the nominal win in {names(nominal)} is " + (
            "not robust to design changes" if fragile else "robust to the design changes we tried")
    conclusion = (
        "Re-estimating the shrinkage parameter every month "
        + ("does" if covid_win else "does not")
        + " help during COVID-19 under the pre-registered rule"
        + (", and the other windows' wins are fragile" if fragile else "")
        + ". "
        + f"In the COVID-19 window re-estimation "
        + ("beat" if covid_win else "gave no clear improvement over")
        + f" a fixed $\\kappa$ chosen on data through {EXTENSION.baseline_train_end.year}, but our evidence is limited to one episode and one family of rules."
    )

    def macro(name, body):
        return f"\\newcommand{{\\{name}}}{{{body}}}\n"

    return (
        "% Generated by src/report_prose.py from the saved extension outputs. Do not edit.\n"
        + macro("UpdateSummaryText", update_text(output))
        + macro("ExtensionResultsText", results)
        + macro("ExtensionRobustnessText", robustness)
        + macro("ExtensionLimitsText", limits)
        + macro("ExtensionHeadline", headline)
        + macro("ExtensionConclusionText", conclusion)
    )


def main(output: Path | None = None) -> None:
    from settings import config

    output = Path(output or config("OUTPUT_DIR"))
    (output / "report_prose.tex").write_text(build(output))
    print(f"wrote {output / 'report_prose.tex'}")


if __name__ == "__main__":
    main()
