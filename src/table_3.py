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


def estimate_table_3(table, panel):
    """Estimate the SDF for the specified Table 3 panel.

    Restrict returns to the paper's sample period and exclude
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

    Returns
    -------
    fit
        Estimated SDF coefficients and cross-validation results.
    clean : pd.DataFrame
        Filtered returns used in estimation.
    """
    start = '1974-02-01' if panel == 'a' else '1968-09-01'
    sample = table.loc[start:'2017-12-31']
    if sample.empty:
        raise ValueError('No observations in paper window')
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
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    stem = f'table_3{panel}'
    comparison.to_csv(output / f'{stem}_comparison.csv', index=False)
    top = fit.coefficients.head(11)[['portfolio','coefficient','abs_t']]
    top.to_csv(output / f'{stem}_estimated.csv', index=False)
    caption = (
        f"Partial replication of Table 3({panel}) using "
        f"{clean.shape[1] - 1:,} managed portfolios from "
        f"{clean.index.min():%B %Y} to "
        f"{clean.index.max():%B %Y}. "
        f"The selected shrinkage parameter is {fit.kappa:.3f}. "
        f"{comparison.in_top_11.sum()} of the 11 published "
        f"top-ranked PC numbers appear among our top 11. "
        "Principal components may differ across independently "
        "constructed portfolio sets."
    )

    top.rename(columns={'abs_t': '|t|'}).to_latex(
        output / f'{stem}_replication.tex',
        index=False,
        float_format='%.3f',
        caption=caption,
        label=f'tab:table_3{panel}_replication'
    )
    pd.DataFrame([dict(start=clean.index.min(), end=clean.index.max(), n_obs=len(clean),
                       n_portfolios=clean.shape[1]-1, kappa=fit.kappa,
                       cv_r2=fit.cv.oos_r2[fit.cv.best_index],
                       overlap=int(comparison.in_top_11.sum()),
                       magnitude_matches=int(comparison.within_magnitude_tolerance.sum()))]).to_csv(
                           output / f'{stem}_metadata.csv', index=False)
    print(top.to_string(index=False))
    print('Partial replication; PC numbers and signs need not correspond across different inputs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=['a','b'])
    parser.add_argument('path', type=Path)
    parser.add_argument('--output', type=Path, default=Path(config('OUTPUT_DIR')))
    args = parser.parse_args()
    main(args.panel, args.path, args.output)
