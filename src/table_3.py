"""Replicate Table 3 of Kozak, Nagel, and Santosh (2020).

Estimate the stochastic discount factor using principal components
of characteristic-managed portfolios with interactions.

Panel A uses anomaly characteristics, while Panel B uses financial
ratios and lagged monthly stock returns. Select the shrinkage
parameter using two-fold cross-validation.

Compare estimated coefficients and absolute t-statistics against
published values and save results as CSV and LaTeX files.

Differences in characteristic coverage and sample periods limit
exact replication of the published results.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from paper_values import TABLE_3A, TABLE_3B
from replication_tolerances import OWN_BUILD
from returns_table import load_returns_table, portfolio_columns
from scs_estimator import estimate_l2
from settings import config


def estimate_table_3(table, panel, end='2017-12-31'):
    """Estimate the SDF for the specified Table 3 panel.

    Restrict returns to the paper's sample period (or, for the update, to the
    paper's start through ``end``) and exclude
    portfolios with more than 20% missing observations.
    Drop remaining incomplete observations and require more
    than 75% of the available dates to remain.

    Estimate the SDF using principal components and L2
    shrinkage with two-fold cross-validation.

    Parameters
    ----------
    table : pd.DataFrame
        Daily portfolio returns and market excess returns.
    panel : str
        'a' for anomaly portfolios or 'b' for WFR portfolios.
    end : str
        Last date of the sample. The default is the paper's end (2017-12-31);
        the update (issue #16) passes the project's ``END_DATE``.

    Returns
    -------
    fit
        Estimated SDF coefficients and cross-validation results.
    clean : pd.DataFrame
        Filtered returns used in estimation.
    """
    # The paper's panel B starts in September 1968, but WRDS financial ratios
    # begin in 1970, so our panel B sample effectively starts in February 1970.
    start = '1974-02-01' if panel == 'a' else '1968-09-01'
    sample = table.loc[start:end]
    if sample.empty:
        raise ValueError(f'No observations between {start} and {end}')
    names = [c for c in portfolio_columns(sample) if sample[c].isna().mean() <= .2]
    if not names:
        raise ValueError('No eligible portfolios')
    clean = sample[['rme', *names]].dropna()
    if len(clean) <= .75 * len(sample):
        raise ValueError('More than 25% of available dates lost to missing returns')
    fit = estimate_l2(clean[names].to_numpy(), clean.rme.to_numpy(), names,
                      rotate_pcs=True, kfold=2, gridsize=100)
    return fit, clean


def compare_table_3(fit, panel):
    """Compare estimated SDF coefficients with published Table 3 values.

    Compare coefficient magnitudes because principal component
    eigenvector signs are arbitrary. Calculate absolute errors
    in coefficient magnitudes and absolute t-statistics.

    Evaluate differences using the own-build replication
    tolerances and identify overlap among the top 11 components.

    Comparisons by PC number are diagnostic because independently
    constructed portfolios may produce different eigenvectors.

    Returns
    -------
    pd.DataFrame
        Published and estimated values, absolute errors,
        tolerance indicators, and top-11 overlap indicators.
    """
    published = TABLE_3A if panel == 'a' else TABLE_3B
    paper = pd.DataFrame(published, columns=['pc','paper_b','paper_abs_t'])
    paper['portfolio'] = 'PC' + paper.pc.astype(str)
    out = paper.merge(fit.coefficients, on='portfolio', how='left')
    out['coef_abs_error'] = (out.coefficient.abs() - out.paper_b.abs()).abs()
    out['t_abs_error'] = (out.abs_t - out.paper_abs_t).abs()
    out['within_magnitude_tolerance'] = ((out.coef_abs_error <= OWN_BUILD.coef_abs) &
                                          (out.t_abs_error <= OWN_BUILD.tstat_abs))
    out['in_top_11'] = out.portfolio.isin(fit.coefficients.head(11).portfolio)
    return out


def table_3_verdict(comparison, tol=OWN_BUILD):
    """Apply the predetermined top-factor overlap tolerance to a comparison.

    The tolerance requires at least ``tol.top_factor_overlap`` of the paper's 11
    listed PC numbers to appear among our 11 largest-|t| components. PC signs
    are arbitrary and the paper reports no kappa for Table 3, so the sign and
    kappa tolerances cannot be applied here; the coefficient and |t| matches are
    reported as diagnostics.

    Returns
    -------
    dict
        ``overlap``, ``required_overlap``, ``overlap_passed``,
        ``magnitude_matches`` and ``n_published``.
    """
    overlap = int(comparison.in_top_11.sum())
    return dict(
        overlap=overlap,
        required_overlap=int(tol.top_factor_overlap),
        overlap_passed=bool(overlap >= tol.top_factor_overlap),
        magnitude_matches=int(comparison.within_magnitude_tolerance.sum()),
        n_published=len(comparison),
    )


def verdict_sentence(verdict):
    """One sentence stating whether the predetermined overlap tolerance was met."""
    outcome = "meets" if verdict['overlap_passed'] else "does NOT meet"
    return (
        f"The top-factor overlap is {verdict['overlap']} of {verdict['n_published']}, which "
        f"{outcome} the predetermined tolerance of at least {verdict['required_overlap']}; "
        f"{verdict['magnitude_matches']} of {verdict['n_published']} published components "
        "are within the coefficient and |t| tolerances."
    )


def check_table_3_inputs(comparison, estimated, stem='table_3'):
    """Refuse to typeset a comparison whose rows could silently misalign.

    The table pairs the published component of rank k with our component of rank k, row by row, so
    both lists must have the same length, be ranked by absolute t-statistic, and agree with the
    ``in_top_11`` flag (which says whether each published PC is among ours).
    """
    if len(comparison) != len(estimated):
        raise ValueError(f"{stem}: {len(comparison)} published rows but {len(estimated)} estimated rows; "
                         "zip() would silently drop the extra rows")
    if len(comparison) == 0:
        raise ValueError(f"{stem}: no rows to typeset")
    for label, column in (("published", comparison['paper_abs_t']), ("estimated", estimated['abs_t'])):
        if column.isna().any():
            raise ValueError(f"{stem}: missing {label} t-statistics")
        if (column.diff().dropna() > 1e-9).any():
            raise ValueError(f"{stem}: the {label} rows are not ranked by absolute t-statistic (largest first)")
    ours = set(estimated['portfolio'])
    expected = [f"PC{int(pc)}" in ours for pc in comparison['pc']]
    if expected != [bool(v) for v in comparison['in_top_11']]:
        raise ValueError(f"{stem}: in_top_11 disagrees with the estimated components; the files do not belong together")


def render_table_3(output, panel):
    """Write ``table_3{panel}_replication.tex`` from the saved CSVs (no estimation).

    Reads ``table_3{panel}_comparison.csv`` (the published values), ``_estimated.csv`` (our 11
    largest components) and ``_metadata.csv`` (sample, kappa, overlap verdict) from ``output``.
    The published components and ours are shown side by side, ranked by absolute t-statistic.
    """
    output = Path(output)
    stem = f'table_3{panel}'
    comparison = pd.read_csv(output / f'{stem}_comparison.csv')
    estimated = pd.read_csv(output / f'{stem}_estimated.csv')
    meta = pd.read_csv(output / f'{stem}_metadata.csv', parse_dates=['start', 'end']).iloc[0]
    check_table_3_inputs(comparison, estimated, stem)
    verdict = dict(overlap=int(meta.overlap), required_overlap=int(meta.required_overlap),
                   overlap_passed=bool(meta.overlap_passed), magnitude_matches=int(meta.magnitude_matches),
                   n_published=len(comparison))
    caption = (
        f"Partial replication of Table 3({panel}) using "
        f"{int(meta.n_portfolios):,} managed portfolios from "
        f"{meta.start:%B %Y} to {meta.end:%B %Y}. "
        f"The selected shrinkage parameter is {meta.kappa:.3f}. "
        f"{int(comparison.in_top_11.sum())} of the 11 published "
        f"top-ranked PC numbers appear among our top 11. "
        f"{verdict_sentence(verdict)} "
        "Principal components may differ across independently "
        "constructed portfolio sets."
    )
    lines = ["\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}",
             f"\\label{{tab:table_3{panel}_replication}}", "\\begin{tabular}{rlrrlrr}", "\\toprule",
             " & \\multicolumn{3}{c}{Paper} & \\multicolumn{3}{c}{Ours} \\\\",
             "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}",
             "Rank & PC & $b$ & $|t|$ & PC & $b$ & $|t|$ \\\\", "\\midrule"]
    for rank, (paper, ours) in enumerate(zip(comparison.itertuples(), estimated.itertuples()), start=1):
        lines.append(f"{rank} & {paper.pc} & {paper.paper_b:.2f} & {paper.paper_abs_t:.2f} & "
                     f"{ours.portfolio.removeprefix('PC')} & {ours.coefficient:.2f} & {ours.abs_t:.2f} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    (output / f'{stem}_replication.tex').write_text("\n".join(lines))


def main(panel, path, output):
    """Run the Table 3 estimation and save replication results.

    Parameters
    ----------
    panel : str
        Table 3 panel to estimate, either 'a' or 'b'.
    path : Path
        Path to the daily portfolio returns parquet file.
    output : Path
        Directory for generated tables and comparison results.

    Saves estimated coefficients, published-value comparisons,
    sample information, selected shrinkage parameter,
    cross-validation R-squared, and replication diagnostics.
    """
    fit, clean = estimate_table_3(load_returns_table(path), panel)
    comparison = compare_table_3(fit, panel)
    verdict = table_3_verdict(comparison)
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    stem = f'table_3{panel}'
    comparison.to_csv(output / f'{stem}_comparison.csv', index=False)
    top = fit.coefficients.head(11)[['portfolio','coefficient','abs_t']]
    top.to_csv(output / f'{stem}_estimated.csv', index=False)
    pd.DataFrame([dict(start=clean.index.min(), end=clean.index.max(), n_obs=len(clean),
                       n_portfolios=clean.shape[1]-1, kappa=fit.kappa,
                       cv_r2=fit.cv.oos_r2[fit.cv.best_index],
                       overlap=verdict['overlap'],
                       required_overlap=verdict['required_overlap'],
                       overlap_passed=verdict['overlap_passed'],
                       magnitude_matches=verdict['magnitude_matches'])]).to_csv(
                           output / f'{stem}_metadata.csv', index=False)
    render_table_3(output, panel)
    print(top.to_string(index=False))
    print(verdict_sentence(verdict))
    print('Partial replication; PC numbers and signs need not correspond across different inputs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=['a','b'])
    parser.add_argument('path', type=Path)
    parser.add_argument('--output', type=Path, default=Path(config('OUTPUT_DIR')))
    args = parser.parse_args()
    main(args.panel, args.path, args.output)
