"""Estimate and compare Table 1(a) using the authors' daily anomaly portfolios."""

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from paper_values import OPTIMAL_KAPPA, TABLE_1A
from reference_portfolios import load_author_anomaly_portfolios
from replication_tolerances import REFERENCE

FREQUENCY_PER_YEAR = 252
CV_FOLDS = 3
KAPPA_GRID_SIZE = 100
MIN_KAPPA = 0.01
COEFFICIENT_STABILITY_THRESHOLD = 0.01

PAPER_LABEL_BY_COLUMN = {
    "r_indrrevlv": "Industry rel. rev. (L.V.)",
    "r_indmomrev": "Ind. mom-reversals",
    "r_indrrev": "Industry rel. reversals",
    "r_season": "Seasonality",
    "r_sue": "Earnings surprises",
    "r_valprof": "Value-profitablity",
    "r_rome": "Return on market equity",
    "r_inv": "Investment/Assets",
    "r_roe": "Return on equity",
    "r_ciss": "Composite issuance",
    "r_mom12": "Momentum (12m)",
}


@dataclass(frozen=True)
class Table1AEstimate:
    """Full-sample L2 estimates and the selected cross-validation result."""

    coefficients: pd.DataFrame
    kappa: float
    cv_r2: float
    n_observations: int
    sample_start: pd.Timestamp
    sample_end: pd.Timestamp


@dataclass(frozen=True)
class Table1AComparison:
    """Comparison of estimated Table 1(a) values with the published values."""

    rows: pd.DataFrame
    top_factor_overlap: int
    kappa_abs_log_error: float
    passed: bool


def _regularized_covariance(returns: np.ndarray) -> np.ndarray:
    """Apply the flat-Wishart covariance regularization used by the paper."""
    sample_covariance = np.cov(returns, rowvar=False, ddof=1)
    n_observations, n_portfolios = returns.shape
    shrinkage = n_portfolios / (n_portfolios + n_observations)
    diagonal_target = np.trace(sample_covariance) / n_portfolios
    return (
        shrinkage * diagonal_target * np.eye(n_portfolios)
        + (1 - shrinkage) * sample_covariance
    )


def _kappa_grid(
    covariance: np.ndarray,
    mean_returns: np.ndarray,
    n_observations: int,
) -> np.ndarray:
    """Build the paper's log grid, bounding it where coefficients stabilize."""
    n_portfolios = len(mean_returns)
    identity = np.eye(n_portfolios)
    initial_kappas = 2.0 ** np.arange(21)
    initial_coefficients = np.column_stack(
        [
            np.linalg.solve(
                covariance
                + (
                    FREQUENCY_PER_YEAR
                    * np.trace(covariance)
                    / n_observations
                    / kappa**2
                )
                * identity,
                mean_returns,
            )
            for kappa in initial_kappas
        ]
    )
    relative_changes = np.mean(
        np.abs(np.diff(initial_coefficients, axis=1))
        / (1 + np.abs(initial_coefficients[:, :-1])),
        axis=0,
    )
    changing_steps = np.flatnonzero(relative_changes > COEFFICIENT_STABILITY_THRESHOLD)
    if changing_steps.size == 0:
        raise ValueError(
            "Could not determine a useful upper kappa bound from the coefficient path."
        )

    upper_kappa = 2.0 ** changing_steps[-1]
    if upper_kappa <= MIN_KAPPA:
        raise ValueError("The estimated kappa range is too small to search.")
    return np.logspace(np.log10(upper_kappa), np.log10(MIN_KAPPA), KAPPA_GRID_SIZE)


def _contiguous_folds(n_observations: int) -> list[np.ndarray]:
    fold_size = n_observations // CV_FOLDS
    return [
        np.arange(index * fold_size, (index + 1) * fold_size)
        for index in range(CV_FOLDS - 1)
    ] + [np.arange((CV_FOLDS - 1) * fold_size, n_observations)]


def estimate_table_1a(portfolios: pd.DataFrame) -> Table1AEstimate:
    """Fit the L2-only SDF and choose kappa by contiguous-fold CV.

    ``portfolios`` must be the frame returned by
    :func:`load_author_anomaly_portfolios`. Market betas are estimated over
    the full sample and removed from each anomaly return; returns are not
    separately volatility-scaled, matching the authors' constant-leverage
    anomaly-portfolio run.
    """
    if list(portfolios.columns[:2]) != ["date", "rme"]:
        raise ValueError("Expected loader output to begin with 'date' and 'rme'.")

    portfolio_columns = list(portfolios.columns[2:])
    if len(portfolio_columns) != 50:
        raise ValueError(
            f"Expected 50 anomaly portfolios; found {len(portfolio_columns)}."
        )
    if portfolios.empty:
        raise ValueError("The portfolio data contains no observations.")

    dates = pd.to_datetime(portfolios["date"], errors="raise")
    if dates.isna().any() or not dates.is_monotonic_increasing:
        raise ValueError("Portfolio dates must be non-missing and sorted ascending.")

    market = portfolios["rme"].to_numpy(dtype=float)
    returns = portfolios[portfolio_columns].to_numpy(dtype=float)
    if not np.isfinite(market).all():
        raise ValueError("Market excess returns ('rme') must be finite.")
    if not np.isfinite(returns).all():
        raise ValueError("Anomaly portfolio returns must be finite.")
    if np.var(market) == 0:
        raise ValueError("Market excess returns must have nonzero variance.")
    if len(returns) // CV_FOLDS < 2:
        raise ValueError("Each contiguous validation fold needs at least two rows.")

    design = np.column_stack((np.ones(len(market)), market))
    market_betas = np.linalg.lstsq(design, returns, rcond=None)[0][1]
    residual_returns = returns - np.outer(market, market_betas)

    n_observations, n_portfolios = residual_returns.shape
    covariance = _regularized_covariance(residual_returns)
    mean_returns = residual_returns.mean(axis=0)
    kappas = _kappa_grid(covariance, mean_returns, n_observations)
    identity = np.eye(n_portfolios)

    folds = _contiguous_folds(n_observations)
    cv_r2 = np.empty(len(kappas))
    for kappa_index, kappa in enumerate(kappas):
        full_sample_penalty = (
            FREQUENCY_PER_YEAR * np.trace(covariance) / n_observations / kappa**2
        )
        cv_penalty = full_sample_penalty / (1 - 1 / CV_FOLDS)
        fold_scores = []
        for test_indices in folds:
            train_mask = np.ones(n_observations, dtype=bool)
            train_mask[test_indices] = False
            train_returns = residual_returns[train_mask]
            test_returns = residual_returns[test_indices]

            train_covariance = _regularized_covariance(train_returns)
            train_mean = train_returns.mean(axis=0)
            coefficients = np.linalg.solve(
                train_covariance + cv_penalty * identity, train_mean
            )

            test_covariance = _regularized_covariance(test_returns)
            test_mean = test_returns.mean(axis=0)
            denominator = test_mean @ test_mean
            if denominator == 0:
                raise ValueError(
                    "A validation fold has zero cross-sectional mean-return norm."
                )
            prediction = test_covariance @ coefficients
            fold_scores.append(1 - np.sum((prediction - test_mean) ** 2) / denominator)
        cv_r2[kappa_index] = np.mean(fold_scores)

    best_index = int(np.argmax(cv_r2))
    best_kappa = float(kappas[best_index])
    penalty = FREQUENCY_PER_YEAR * np.trace(covariance) / n_observations / best_kappa**2
    penalized_covariance = covariance + penalty * identity
    inverse = np.linalg.inv(penalized_covariance)
    coefficients = inverse @ mean_returns
    standard_errors = np.sqrt(np.diag(inverse) / n_observations)
    absolute_t = np.abs(coefficients / standard_errors)

    table = pd.DataFrame(
        {
            "portfolio": portfolio_columns,
            "paper_label": [
                PAPER_LABEL_BY_COLUMN.get(column) for column in portfolio_columns
            ],
            "coefficient": coefficients,
            "abs_t": absolute_t,
        }
    ).sort_values("abs_t", ascending=False, kind="stable", ignore_index=True)

    return Table1AEstimate(
        coefficients=table,
        kappa=best_kappa,
        cv_r2=float(cv_r2[best_index]),
        n_observations=n_observations,
        sample_start=pd.Timestamp(dates.iloc[0]),
        sample_end=pd.Timestamp(dates.iloc[-1]),
    )


def compare_table_1a(estimate: Table1AEstimate) -> Table1AComparison:
    """Compare the paper's listed factors using the fixed reference tolerances."""
    estimated_by_label = estimate.coefficients.set_index("paper_label")
    rows = []
    for label, paper_coefficient, paper_t in TABLE_1A:
        if label in estimated_by_label.index:
            row = estimated_by_label.loc[label]
            estimated_coefficient = float(row["coefficient"])
            estimated_t = float(row["abs_t"])
            portfolio = str(row["portfolio"])
            coefficient_error = abs(estimated_coefficient - paper_coefficient)
            t_error = abs(estimated_t - paper_t)
            sign_matches = np.sign(estimated_coefficient) == np.sign(paper_coefficient)
            within_tolerance = (
                coefficient_error <= REFERENCE.coef_abs
                and t_error <= REFERENCE.tstat_abs
                and (sign_matches or not REFERENCE.require_coef_sign)
            )
        else:
            portfolio = ""
            estimated_coefficient = np.nan
            estimated_t = np.nan
            coefficient_error = np.inf
            t_error = np.inf
            within_tolerance = False
        rows.append(
            {
                "paper_label": label,
                "portfolio": portfolio,
                "coefficient_paper": paper_coefficient,
                "coefficient_estimated": estimated_coefficient,
                "coefficient_abs_error": coefficient_error,
                "abs_t_paper": paper_t,
                "abs_t_estimated": estimated_t,
                "abs_t_error": t_error,
                "within_tolerance": within_tolerance,
            }
        )

    comparison_rows = pd.DataFrame(rows)
    expected_labels = {label for label, _, _ in TABLE_1A}
    top_labels = set(estimate.coefficients.head(len(TABLE_1A))["paper_label"].dropna())
    overlap = len(expected_labels & top_labels)
    expected_kappa = OPTIMAL_KAPPA["50 anomaly portfolios"]
    kappa_error = abs(np.log(estimate.kappa) - np.log(expected_kappa))
    passed = (
        comparison_rows["within_tolerance"].all()
        and overlap >= REFERENCE.top_factor_overlap
        and kappa_error <= REFERENCE.log_kappa_abs
    )
    return Table1AComparison(
        rows=comparison_rows,
        top_factor_overlap=overlap,
        kappa_abs_log_error=float(kappa_error),
        passed=bool(passed),
    )


def main() -> int:
    default_input = (
        Path(__file__).resolve().parents[1]
        / "_data"
        / "managed_portfolios_anom_d_50.csv"
    )
    parser = argparse.ArgumentParser(
        description="Estimate and compare Table 1(a) on the authors' portfolios."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=default_input,
        help="Path to the authors' managed_portfolios_anom_d_50.csv",
    )
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(
            f"Benchmark CSV not found at {args.input}; download it into _data first."
        )

    portfolios = load_author_anomaly_portfolios(args.input)
    estimate = estimate_table_1a(portfolios)
    comparison = compare_table_1a(estimate)

    print(
        f"Sample: {estimate.sample_start.date()} to {estimate.sample_end.date()} "
        f"({estimate.n_observations:,} daily observations)"
    )
    print(
        f"Selected kappa: {estimate.kappa:.4f} "
        f"(paper reports approximately "
        f"{OPTIMAL_KAPPA['50 anomaly portfolios']:.2f})"
    )
    print(f"Mean out-of-fold cross-sectional R2: {estimate.cv_r2:.4f}")
    print(
        f"Top-factor overlap: {comparison.top_factor_overlap}/"
        f"{len(TABLE_1A)}; max |log(kappa) error|: "
        f"{comparison.kappa_abs_log_error:.4f}"
    )
    print(
        comparison.rows.to_string(
            index=False, float_format=lambda value: f"{value:.3f}"
        )
    )
    print(f"Reference comparison: {'PASS' if comparison.passed else 'FAIL'}")
    return 0 if comparison.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
