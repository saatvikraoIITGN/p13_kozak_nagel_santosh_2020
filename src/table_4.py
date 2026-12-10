"""Replicate Table 4: the out-of-sample alpha of the SDF-implied MVE portfolio.

Kozak, Nagel, and Santosh (2020), Section 5. The whole estimation, including the
strength of shrinkage, uses data up to the end of 2004; 2005-2017 is withheld.

Procedure (all estimates on the training sample only):

1. Market betas of every managed portfolio are estimated on the training sample
   and used to orthogonalize both samples (training betas applied out of sample).
2. The L2 SDF coefficients ``b`` are estimated on the training sample with kappa
   chosen by 3-fold contiguous cross-validation *within* the training sample.
3. The MVE portfolio is ``P_t = b'F_t`` over the withheld sample, rescaled to
   the standard deviation of the market there.
4. Its alpha is the intercept of ``P_t`` on each benchmark's MVE return:

   - CAPM: the benchmark is a zero return, so the alpha is the mean of ``P``.
   - FF 6-factor: unregularized MVE weights ``Sigma^-1 mu`` from the five
     non-market factors (SMB, HML, RMW, CMA, UMD, orthogonalized with training
     betas), estimated on the training sample and applied out of sample.
   - Characteristic-sparse: the dual-penalty SDF with five nonzero factors
     (kappa chosen by cross-validation among five-factor models), applied out of sample.
   - PC-sparse: the same with at most five principal components (the rotation is
     estimated on the training sample).

Alphas are annualized, in percent; standard errors are the OLS intercept
standard errors (annualized). Only the first row of the paper's table (the 50
anomaly portfolios) can be replicated on the authors' posted data; the WFR and
interaction rows need data that are not posted.
"""

from pathlib import Path

import numpy as np
import pandas as pd

import scs_estimator as se
from paper_values import TABLE_4, TABLE_4_BENCHMARKS
from replication_tolerances import REFERENCE, Tolerances
from returns_table import MARKET_COLUMN, complete_cases, portfolio_columns

FREQ = 252
N_SPARSE = 5  # the paper's sparse benchmarks keep five factors
FACTOR_NAMES = ["smb", "hml", "rmw", "cma", "umd"]


# --------------------------------------------------------------------------
# Data: Fama-French factors from the authors' posted files (percent -> decimal)
# --------------------------------------------------------------------------
def load_french_factors(directory):
    """Daily Fama-French five factors plus momentum, in decimal returns, indexed by date.

    Reads ``F-F_Research_Data_5_Factors_2x3_daily.csv`` and
    ``F-F_Momentum_Factor_daily.csv`` from ``directory`` (the authors' copies of
    Ken French's files; values are in percent). Columns: mktrf, smb, hml, rmw,
    cma, rf, umd.
    """
    directory = Path(directory)
    five = pd.read_csv(directory / "F-F_Research_Data_5_Factors_2x3_daily.csv")
    mom = pd.read_csv(directory / "F-F_Momentum_Factor_daily.csv")
    five.columns = [c.strip() for c in five.columns]
    mom.columns = [c.strip() for c in mom.columns]
    for frame in (five, mom):
        frame["Date"] = pd.to_datetime(frame["Date"].astype(str).str.strip(), format="%Y/%m/%d")
        frame.set_index("Date", inplace=True)
    out = five.rename(columns={"Mkt-RF": "mktrf", "SMB": "smb", "HML": "hml", "RMW": "rmw", "CMA": "cma", "RF": "rf"})
    out["umd"] = mom["Mom"]
    out = out.dropna() / 100.0
    out.index.name = "date"
    return out


# --------------------------------------------------------------------------
# Regression and benchmark pieces
# --------------------------------------------------------------------------
def ols_alpha(y, x=None):
    """Intercept and its standard error from regressing ``y`` on a constant (and ``x``).

    With ``x=None`` the regression has only a constant, so the alpha is the mean
    of ``y`` (the CAPM case: the benchmark return is zero).
    """
    y = np.asarray(y, dtype=float)
    columns = [np.ones(len(y))] + ([] if x is None else [np.asarray(x, dtype=float)])
    design = np.column_stack(columns)
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    residuals = y - design @ coefficients
    dof = len(y) - design.shape[1]
    covariance = residuals @ residuals / dof * np.linalg.inv(design.T @ design)
    return float(coefficients[0]), float(np.sqrt(covariance[0, 0]))


def annualize_percent(daily_value, freq=FREQ):
    """Daily decimal return to annualized percent."""
    return daily_value * freq * 100.0


def unregularized_mve_weights(train_factors):
    """Sample MVE weights ``Sigma^-1 mu`` (no regularization) from a training sample."""
    train_factors = np.asarray(train_factors, dtype=float)
    return np.linalg.solve(np.cov(train_factors, rowvar=False), train_factors.mean(axis=0))


def sparse_coefficients(train_returns, n_factors=N_SPARSE, kfold=se.DEFAULT_KFOLD, freq=FREQ):
    """Dual-penalty SDF coefficients with ``n_factors`` active factors, trained on ``train_returns``.

    kappa is chosen by cross-validation among models with exactly that many
    factors; the coefficients are then estimated on the whole training sample.
    """
    train_returns = np.asarray(train_returns, dtype=float)
    n_obs = len(train_returns)
    covariance = se.regularized_covariance(train_returns)
    mean = train_returns.mean(axis=0)
    kappas = se.kappa_grid(covariance, mean, n_obs, freq)
    surface = se.cross_validate_l1l2(train_returns, kappas, n_nonzero=[n_factors], kfold=kfold, freq=freq)
    penalty = float(se.kappa_to_penalty(surface.best_kappa, covariance, n_obs, freq))
    return se.l1l2_coefficients(covariance, mean, penalty, n_factors), surface.best_kappa


# --------------------------------------------------------------------------
# One row of Table 4
# --------------------------------------------------------------------------
def split(table, train_end, test_start, test_end):
    """Training and withheld samples of a returns table (complete cases, market included)."""
    table = complete_cases(table, include_market=True)
    train = table.loc[table.index <= pd.Timestamp(train_end)]
    test = table.loc[(table.index >= pd.Timestamp(test_start)) & (table.index <= pd.Timestamp(test_end))]
    return train, test


def table_4_row(table, factors, train_end="2004-12-31", test_start="2005-01-01", test_end="2017-12-31",
                kfold=se.DEFAULT_KFOLD, freq=FREQ):
    """Alphas and standard errors (annualized %) against the four benchmarks for one SDF factor set.

    ``table`` is a returns table; ``factors`` the daily Fama-French factors from
    :func:`load_french_factors`. Everything that is estimated uses the training
    sample only. Returns ``(row, details)``: ``row`` maps each benchmark in
    ``TABLE_4_BENCHMARKS`` to ``(alpha, se)``; ``details`` has the chosen kappas
    and the withheld-sample MVE and benchmark return series.
    """
    train, test = split(table, train_end, test_start, test_end)
    names = portfolio_columns(train)
    train_raw, test_raw = train[names].to_numpy(float), test[names].to_numpy(float)
    train_mkt, test_mkt = train[MARKET_COLUMN].to_numpy(float), test[MARKET_COLUMN].to_numpy(float)

    # 1. betas from the training sample only, applied to both samples
    betas = se.estimate_betas(train_raw, train_mkt)
    train_resid, _ = se.demarket(train_raw, train_mkt, betas)
    test_resid, _ = se.demarket(test_raw, test_mkt, betas)

    # 2.-3. L2 SDF on the training sample; MVE portfolio out of sample, scaled to the market's volatility
    estimate = se.estimate_l2(train_raw, train_mkt, names, kfold=kfold, freq=freq, betas=betas)
    b = estimate.coefficients.set_index("portfolio")["coefficient"].reindex(names).to_numpy()
    mve = test_resid @ b
    mve = mve * (test_mkt.std(ddof=1) / mve.std(ddof=1))

    # 4. benchmark MVE returns over the withheld sample
    ff_train = factors.loc[factors.index.isin(train.index), FACTOR_NAMES]
    ff_test = factors.loc[factors.index.isin(test.index), FACTOR_NAMES]
    ff_mkt_train = factors.loc[ff_train.index, "mktrf"].to_numpy(float)
    ff_mkt_test = factors.loc[ff_test.index, "mktrf"].to_numpy(float)
    ff_betas = se.estimate_betas(ff_train.to_numpy(float), ff_mkt_train)
    ff_train_resid, _ = se.demarket(ff_train.to_numpy(float), ff_mkt_train, ff_betas)
    ff_test_resid, _ = se.demarket(ff_test.to_numpy(float), ff_mkt_test, ff_betas)
    ff6 = pd.Series(ff_test_resid @ unregularized_mve_weights(ff_train_resid), index=ff_test.index)

    b_char, kappa_char = sparse_coefficients(train_resid, kfold=kfold, freq=freq)
    char_sparse = pd.Series(test_resid @ b_char, index=test.index)

    rotation = se.pc_rotation(train_resid)
    b_pc, kappa_pc = sparse_coefficients(train_resid @ rotation, kfold=kfold, freq=freq)
    pc_sparse = pd.Series((test_resid @ rotation) @ b_pc, index=test.index)

    mve_series = pd.Series(mve, index=test.index)
    row = {}
    for name, benchmark in [("CAPM", None), ("FF 6-factor", ff6), ("Char.-sparse", char_sparse), ("PC-sparse", pc_sparse)]:
        if benchmark is None:
            alpha, error = ols_alpha(mve_series.to_numpy())
        else:
            joint = pd.concat([mve_series, benchmark], axis=1, join="inner")
            alpha, error = ols_alpha(joint.iloc[:, 0].to_numpy(), joint.iloc[:, 1].to_numpy())
        row[name] = (annualize_percent(alpha, freq), annualize_percent(error, freq))
    details = {
        "kappa_l2": estimate.kappa, "kappa_char_sparse": kappa_char, "kappa_pc_sparse": kappa_pc,
        "n_train": len(train), "n_test": len(test), "mve": mve_series,
        "benchmarks": {"FF 6-factor": ff6, "Char.-sparse": char_sparse, "PC-sparse": pc_sparse},
    }
    return row, details


def compare_table_4_row(row, paper_row, tol: Tolerances = REFERENCE):
    """Compare each cell with the paper under the pre-set tolerances.

    A cell passes if the alpha is within ``alpha_abs_in_paper_se`` paper standard errors
    and our standard error is within ``alpha_se_rel`` (relative) of the paper's.
    """
    rows = []
    for benchmark in TABLE_4_BENCHMARKS:
        alpha, error = row[benchmark]
        paper_alpha, paper_error = paper_row[benchmark]
        alpha_gap = abs(alpha - paper_alpha) / paper_error
        se_gap = abs(error / paper_error - 1)
        rows.append(
            {
                "benchmark": benchmark, "alpha_paper": paper_alpha, "alpha_ours": alpha,
                "se_paper": paper_error, "se_ours": error,
                "alpha_gap_in_paper_se": alpha_gap, "se_rel_gap": se_gap,
                "passed": bool(alpha_gap <= tol.alpha_abs_in_paper_se and se_gap <= tol.alpha_se_rel),
            }
        )
    return pd.DataFrame(rows)


PAPER_ROW_50_ANOMALIES = TABLE_4["50 anomaly portfolios"]


# --------------------------------------------------------------------------
# Outputs
# --------------------------------------------------------------------------
def _tex(text):
    for char in "&%$#_":
        text = text.replace(char, "\\" + char)
    return text


def table_4_tex(comparison, details):
    """LaTeX table of our Table 4 row against the paper's, with a caption that states the result."""
    n_ok = int(comparison["passed"].sum())
    missed = comparison.loc[~comparison["passed"]]
    miss_text = " ".join(
        f"The {r.benchmark} cell is {r.alpha_ours:.2f} against the paper's {r.alpha_paper:.2f} "
        f"({r.alpha_gap_in_paper_se:.2f} paper standard errors), outside the pre-set tolerance."
        for r in missed.itertuples()
    )
    caption = (
        f"Authors' posted 50 anomaly portfolios (first row of the paper's Table 4): annualized out-of-sample "
        f"alpha (\\%) of the MVE portfolio in the withheld 2005--2017 sample, with all estimation on data "
        f"through 2004. {n_ok} of {len(comparison)} cells are "
        f"within the pre-set tolerance. {miss_text} The paper's other two rows (80 WFR portfolios and "
        f"1,375 interactions) use portfolios the authors do not post; they are reported separately, "
        f"on our own build."
    )
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small", f"\\caption{{{caption}}}", "\\label{tab:replication_4}",
        "\\begin{tabular}{lrrrrl}", "\\toprule",
        "Benchmark & $\\alpha$ paper & $\\alpha$ ours & s.e. paper & s.e. ours & Within tol. \\\\", "\\midrule",
    ]
    for r in comparison.itertuples():
        lines.append(
            f"{_tex(r.benchmark)} & {r.alpha_paper:.2f} & {r.alpha_ours:.2f} & {r.se_paper:.2f} & "
            f"{r.se_ours:.2f} & {'Yes' if r.passed else 'No'} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def build_table_4_outputs(table, factors, output_dir, tol: Tolerances = REFERENCE):
    """Run the first row of Table 4 and write the comparison (csv and tex) to ``output_dir``."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    row, details = table_4_row(table, factors)
    comparison = compare_table_4_row(row, PAPER_ROW_50_ANOMALIES, tol)
    comparison.to_csv(output_dir / "table_4_replication.csv", index=False)
    (output_dir / "table_4_replication.tex").write_text(table_4_tex(comparison, details))
    return comparison, details


if __name__ == "__main__":
    from reference_portfolios import load_author_anomaly_portfolios
    from returns_table import from_date_column
    from settings import config

    kozak = Path(config("DATA_DIR")) / "kozak"
    reference = from_date_column(load_author_anomaly_portfolios(kozak / "managed_portfolios_anom_d_50.csv"))
    result, info = build_table_4_outputs(reference, load_french_factors(kozak), Path(config("OUTPUT_DIR")))
    print(result.round(2).to_string(index=False))
    print({k: round(v, 3) for k, v in info.items() if k.startswith("kappa")})
