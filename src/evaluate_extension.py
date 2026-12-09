"""Evaluation of the walk-forward comparison on the pre-registered windows.

Metrics (``extension_spec.EXTENSION.metrics``), computed on the out-of-sample
days of each window for each arm:

- ``oos_sharpe``: annualized Sharpe ratio of the arm's daily out-of-sample SDF
  portfolio return ``p_t`` (mean / std(ddof=1) * sqrt(252)).
- ``oos_r2``: cross-sectional R^2 ``1 - |fitted - target|^2 / |target|^2`` with
  ``target_i`` the window mean of asset i's market-adjusted return and
  ``fitted_i = cov(r_i, p)`` over the window. With a constant coefficient vector
  ``b`` this equals the paper's ``Sigma_test b`` (up to the unregularized
  covariance), so the metric is the paper's, extended to coefficients that
  change from block to block.

The win rule is the pre-registered one in the spec: rolling wins a window only
if it is better on BOTH metrics against the reference arm; otherwise the
window is reported as "no clear improvement".

Supplementary (not part of the win rule): a paired moving-block bootstrap of
the rolling-minus-fixed difference in each metric, to show how much of a gap
could be noise. A window with ~250 days gives a very noisy Sharpe.
"""

import numpy as np
import pandas as pd

from extension_spec import EXTENSION

FREQ = 252
BOOTSTRAP_BLOCK = 21
BOOTSTRAP_DRAWS = 1000
BOOTSTRAP_SEED = 20261206


def windows(spec=EXTENSION):
    """Named evaluation windows in a fixed order: the main one first."""
    out = {"covid": (spec.covid_start, spec.covid_end)}
    out.update(spec.comparison_windows)
    return out


def sharpe(returns):
    """Annualized Sharpe ratio of daily returns."""
    returns = np.asarray(returns, dtype=float)
    return float(np.sqrt(FREQ) * returns.mean() / returns.std(ddof=1))


def cross_sectional_r2(residuals, portfolio):
    """Cross-sectional R^2 of ``cov(r_i, p)`` against ``mean(r_i)`` (see module docstring)."""
    residuals = np.asarray(residuals, dtype=float)
    portfolio = np.asarray(portfolio, dtype=float)
    target = residuals.mean(axis=0)
    fitted = ((residuals - target).T @ (portfolio - portfolio.mean())) / len(portfolio)
    return float(1 - np.sum((fitted - target) ** 2) / np.sum(target**2))


def _slice(result, start, end):
    days = (result.oos_returns.index >= pd.Timestamp(start)) & (result.oos_returns.index <= pd.Timestamp(end))
    return result.oos_returns[days], result.oos_residuals[days]


def evaluate(result, spec=EXTENSION, arms=None):
    """Metrics per (window, arm); returns a long DataFrame."""
    arms = arms or list(result.oos_returns.columns)
    rows = []
    for window, (start, end) in windows(spec).items():
        returns, residuals = _slice(result, start, end)
        if len(returns) < 2:
            raise ValueError(f"Window {window!r} has no out-of-sample days.")
        for arm in arms:
            rows.append(
                {
                    "window": window,
                    "arm": arm,
                    "n_days": len(returns),
                    "oos_r2": cross_sectional_r2(residuals.to_numpy(), returns[arm].to_numpy()),
                    "oos_sharpe": sharpe(returns[arm]),
                }
            )
    return pd.DataFrame(rows)


def verdicts(metrics, candidate="rolling", reference="fixed_kappa"):
    """Pre-registered win rule per window: both metrics must favour the candidate."""
    rows = []
    for window, group in metrics.groupby("window", sort=False):
        c = group.set_index("arm").loc[candidate]
        r = group.set_index("arm").loc[reference]
        better = bool(c["oos_r2"] > r["oos_r2"] and c["oos_sharpe"] > r["oos_sharpe"])
        rows.append(
            {
                "window": window,
                "reference": reference,
                "r2_diff": c["oos_r2"] - r["oos_r2"],
                "sharpe_diff": c["oos_sharpe"] - r["oos_sharpe"],
                "verdict": f"{candidate} better" if better else "no clear improvement",
            }
        )
    return pd.DataFrame(rows)


def bootstrap_differences(result, window, spec=EXTENSION, candidate="rolling", reference="fixed_kappa",
                          draws=BOOTSTRAP_DRAWS, block=BOOTSTRAP_BLOCK, seed=BOOTSTRAP_SEED):
    """Paired moving-block bootstrap of candidate-minus-reference differences in one window.

    Returns the share of draws in which the candidate is better and the 5th/95th
    percentiles of each difference. Windows shorter than four blocks use a shorter block
    (``n // 4`` days, at least 1), so any window the evaluation accepts can be bootstrapped.
    """
    start, end = windows(spec)[window]
    returns, residuals = _slice(result, start, end)
    p = returns[[candidate, reference]].to_numpy()
    r = residuals.to_numpy()
    n = len(p)
    # A window shorter than a few blocks cannot be resampled in 21-day blocks; shrink the block so
    # that there are at least four per window (a one-day block, i.e. an ordinary bootstrap, at the least).
    block = max(1, min(block, n // 4))
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block))
    r2_diff, sharpe_diff = np.empty(draws), np.empty(draws)
    for d in range(draws):
        starts = rng.integers(0, n - block + 1, n_blocks)
        pick = (starts[:, None] + np.arange(block)).ravel()[:n]
        r2_diff[d] = cross_sectional_r2(r[pick], p[pick, 0]) - cross_sectional_r2(r[pick], p[pick, 1])
        sharpe_diff[d] = sharpe(p[pick, 0]) - sharpe(p[pick, 1])
    q = [0.05, 0.95]
    return {
        "window": window,
        "share_rolling_better_r2": float((r2_diff > 0).mean()),
        "share_rolling_better_sharpe": float((sharpe_diff > 0).mean()),
        "r2_diff_p05": float(np.quantile(r2_diff, q[0])), "r2_diff_p95": float(np.quantile(r2_diff, q[1])),
        "sharpe_diff_p05": float(np.quantile(sharpe_diff, q[0])), "sharpe_diff_p95": float(np.quantile(sharpe_diff, q[1])),
    }
