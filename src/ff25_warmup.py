"""Replicate Figures 2a and 2b using the Fama-French 25 portfolios."""

from base64 import b64encode
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from clean_ff25 import prepare_ff25
from scs_estimator import (
    DEFAULT_KFOLD,
    contiguous_folds,
    cross_sectional_r2,
    cross_validate_l1l2,
    cross_validate_l2,
    kappa_grid,
    kappa_to_penalty,
    l2_coefficients,
    pc_rotation,
    regularized_covariance,
)
from settings import config

FIGURE_2A_NAME = "fig2a_l2_model_selection"
FIGURE_2B_NAME = "fig2b_sparsity"
FIGURE_NAMES = (FIGURE_2A_NAME, FIGURE_2B_NAME)
FIGURE_FORMATS = ("parquet", "png", "html")


def figure_2a(returns):
    """Calculate cross-sectional R-squared across shrinkage values."""

    # Calculate the mean and covariance of portfolio returns
    mean = returns.mean(axis=0)
    covariance = regularized_covariance(returns)

    # Generate the different kappa values to test
    kappas = kappa_grid(covariance, mean, len(returns))

    # Perform three-fold cross-validation
    cv = cross_validate_l2(returns, kappas)

    # Store the results
    results = pd.DataFrame(
        {
            "kappa": cv.kappas,
            "is_r2": cv.is_r2,
            "oos_r2": cv.oos_r2,
            "oos_r2_se": cv.oos_r2_se,
        }
    )

    return results


def plot_figure_2a(results):
    """Plot in-sample and out-of-sample cross-sectional R-squared."""

    fig, ax = plt.subplots(figsize=(6, 4))

    # In-sample R-squared
    ax.plot(
        results["kappa"],
        results["is_r2"],
        color="tab:blue",
        linestyle="--",
        label="In-sample",
    )

    # Out-of-sample R-squared
    ax.plot(results["kappa"], results["oos_r2"], color="tab:orange", label="OOS CV")

    # Upper standard error bound
    ax.plot(
        results["kappa"],
        results["oos_r2"] + results["oos_r2_se"],
        color="tab:orange",
        linestyle=":",
        label="OOS CV ± 1 s.e.",
    )

    # Lower standard error bound
    ax.plot(
        results["kappa"],
        results["oos_r2"] - results["oos_r2_se"],
        color="tab:orange",
        linestyle=":",
    )

    # Match the paper's plotting range and labels
    ax.set_xscale("log")
    ax.set_xlim(0.01, 2)
    ax.set_ylim(0, 0.9)

    ax.set_xlabel(r"Root expected SR$^2$ (prior), $\kappa$")
    ax.set_ylabel(r"IS/OOS cross-sectional $R^2$")

    ax.grid(True, which="both", alpha=0.15)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    return fig


def ff_benchmark(returns, factors, kappa):
    """Price the FF25 with SMB/HML and common shrinkage toward zero.

    Footnote 12 calls for level shrinkage. The exact multiplier for the black X
    could not be verified from the paper or the public MATLAB code. We
    approximate it using the L2 multiplier for the leading FF25 principal
    component, which Section 4.1 relates to the Fama-French benchmark.
    """
    n_days = len(returns)
    n_folds = DEFAULT_KFOLD
    full_covariance = regularized_covariance(returns)
    full_penalty = kappa_to_penalty(kappa, full_covariance, n_days)

    # Match the ridge curve's penalty adjustment for the shorter training sample.
    training_fraction = 1 - 1 / n_folds
    fold_penalty = full_penalty / training_fraction
    test_folds = contiguous_folds(n_days, n_folds)
    fold_scores = []

    for test_indices in test_folds:
        # Every date outside the current test block belongs to the training set.
        training_mask = np.ones(n_days, dtype=bool)
        training_mask[test_indices] = False

        # Fit SMB and HML first with a zero penalty to get unshrunk SDF weights.
        training_factors = factors[training_mask]
        factor_covariance = regularized_covariance(training_factors)
        factor_means = training_factors.mean(axis=0)
        unshrunk_weights = l2_coefficients(factor_covariance, factor_means, 0)

        # The largest covariance eigenvalue is the leading PC's variance.
        # Using its multiplier for both weights preserves their relative size.
        training_returns = returns[training_mask]
        training_covariance = regularized_covariance(training_returns)
        pc_variances = np.linalg.eigvalsh(training_covariance)
        leading_variance = pc_variances[-1]
        denominator = leading_variance + fold_penalty
        shrinkage_multiplier = leading_variance / denominator
        benchmark_weights = shrinkage_multiplier * unshrunk_weights

        # Predicted portfolio means are covariances with the benchmark SDF return.
        test_returns = returns[test_indices]
        test_factors = factors[test_indices]
        benchmark_return = test_factors @ benchmark_weights
        joint_returns = np.column_stack((test_returns, benchmark_return))
        joint_covariance = regularized_covariance(joint_returns)
        predicted_means = joint_covariance[:-1, -1]
        actual_means = test_returns.mean(axis=0)
        fold_r2 = cross_sectional_r2(predicted_means, actual_means)
        fold_scores.append(fold_r2)

    return np.mean(fold_scores)


def figure_2b(returns, factors, l2_results):
    """Calculate the best OOS R-squared for each level of sparsity."""

    # Convert portfolio returns into principal components
    pcs = returns @ pc_rotation(returns)

    kappas = l2_results["kappa"].to_numpy()
    n_assets = returns.shape[1]
    n_factors = np.arange(1, n_assets)

    # Cross-validation using original portfolios and PCs
    raw_cv = cross_validate_l1l2(returns, kappas, n_nonzero=n_factors)

    pc_cv = cross_validate_l1l2(pcs, kappas, n_nonzero=n_factors)

    # Each column holds the results for one factor count, across all kappas.
    raw_best_kappas = []
    pc_best_kappas = []
    raw_standard_errors = []
    pc_standard_errors = []
    for column in range(len(n_factors)):
        raw_scores = raw_cv.oos_r2[:, column]
        pc_scores = pc_cv.oos_r2[:, column]
        raw_best_row = raw_scores.argmax()
        pc_best_row = pc_scores.argmax()

        # Use the standard error at the same kappa that gave the best score.
        raw_best_kappas.append(kappas[raw_best_row])
        pc_best_kappas.append(kappas[pc_best_row])
        raw_standard_errors.append(raw_cv.oos_r2_se[raw_best_row, column])
        pc_standard_errors.append(pc_cv.oos_r2_se[pc_best_row, column])

    # Store the best R-squared and the matching kappa and standard error.
    results = pd.DataFrame(
        {
            "n_factors": n_factors,
            "raw_r2": raw_cv.oos_r2.max(axis=0),
            "pc_r2": pc_cv.oos_r2.max(axis=0),
            "raw_kappa": raw_best_kappas,
            "pc_kappa": pc_best_kappas,
            "raw_se": raw_standard_errors,
            "pc_se": pc_standard_errors,
        }
    )

    # With all 25 factors eligible, the L1 penalty is zero. The L2 fit
    # is the same in either basis, so use the maximum from Figure 2a.
    best_l2_row = l2_results["oos_r2"].idxmax()
    best = l2_results.loc[best_l2_row]
    results.loc[len(results)] = {
        "n_factors": n_assets,
        "raw_r2": best["oos_r2"],
        "pc_r2": best["oos_r2"],
        "raw_kappa": best["kappa"],
        "pc_kappa": best["kappa"],
        "raw_se": best["oos_r2_se"],
        "pc_se": best["oos_r2_se"],
    }
    results["n_factors"] = results["n_factors"].astype(int)

    # The black X is a single point at two factors.
    results["ff_r2"] = np.nan
    benchmark_r2 = ff_benchmark(returns, factors, best["kappa"])
    benchmark_row = results["n_factors"] == factors.shape[1]
    results.loc[benchmark_row, "ff_r2"] = benchmark_r2
    return results


def plot_figure_2b(results):
    """Plot OOS R-squared for different numbers of factors."""

    fig, ax = plt.subplots(figsize=(6, 4))

    # Original portfolios
    ax.plot(
        results["n_factors"],
        results["raw_r2"],
        color="tab:blue",
        label="Characteristics",
    )

    # Principal components
    ax.plot(
        results["n_factors"],
        results["pc_r2"],
        color="tab:orange",
        linestyle="--",
        label="PCs",
    )

    # Lower standard error bound for original portfolios
    ax.plot(
        results["n_factors"],
        results["raw_r2"] - results["raw_se"],
        color="tab:blue",
        linestyle=":",
    )

    # Lower standard error bound for PCs
    ax.plot(
        results["n_factors"],
        results["pc_r2"] - results["pc_se"],
        color="tab:orange",
        linestyle=":",
    )

    benchmark = results.dropna(subset=["ff_r2"])
    ax.plot(
        benchmark["n_factors"],
        benchmark["ff_r2"],
        "kx",
        label="Fama–French 3-factor model",
        zorder=5,
    )

    ax.set_xscale("log")
    ax.set_xlim(1, results["n_factors"].max())
    ax.set_ylim(0, 0.65)

    ax.set_xticks([1, 10], ["1", "10"])

    ax.set_xlabel("Number of variables in the SDF")
    ax.set_ylabel(r"OOS cross-sectional $R^2$")

    ax.grid(True, which="both", alpha=0.15)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    return fig


def save_figure(output_dir, name, results, figure):
    """Save a panel's numerical results, report image, and ChartBook page."""
    data_path = output_dir / f"{name}.parquet"
    results.to_parquet(data_path, index=False)

    image_path = output_dir / f"{name}.png"
    figure.savefig(image_path, dpi=200)
    plt.close(figure)

    # Embed the report image in the HTML so ChartBook can display it on its own.
    image_bytes = image_path.read_bytes()
    encoded_bytes = b64encode(image_bytes)
    encoded_image = encoded_bytes.decode("ascii")
    html = (
        f'<!doctype html><img alt="{name}" src="data:image/png;base64,{encoded_image}" '
        'style="max-width:100%;max-height:95vh">'
    )
    html_path = output_dir / f"{name}.html"
    html_path.write_text(html, encoding="utf-8")


def main():
    """Generate the two plots and the numerical data behind them."""
    output_dir = config("OUTPUT_DIR")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    portfolio_returns, _market, benchmark_factors = prepare_ff25()
    l2_results = figure_2a(portfolio_returns)
    # Panel 2b uses the same kappa grid and the best L2 fit from panel 2a.
    sparsity_results = figure_2b(portfolio_returns, benchmark_factors, l2_results)

    l2_figure = plot_figure_2a(l2_results)
    save_figure(output_dir, FIGURE_2A_NAME, l2_results, l2_figure)

    sparsity_figure = plot_figure_2b(sparsity_results)
    save_figure(output_dir, FIGURE_2B_NAME, sparsity_results, sparsity_figure)


if __name__ == "__main__":
    plt.switch_backend("Agg")
    main()
