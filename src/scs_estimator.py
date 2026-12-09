"""The Kozak-Nagel-Santosh (2020) shrinkage estimator, generic to any returns table.

Python port of the authors' public MATLAB code (github.com/serhiykozak/SCS:
``SCS_L2est.m``, ``SCS_L1L2est.m``, ``l2est.m``, ``regcov.m``,
``cross_validate.m``, ``cvpartition_contiguous.m``, ``elasticnet_sdf_HJdist.m``).
It works on the returns-table format (``returns_table.py``) but the core
functions take plain NumPy arrays so they can be tested on synthetic data.

Model and units
---------------
Returns ``r`` (T x N, decimal, one row per period) have mean ``y`` and
regularized covariance ``X`` (flat-Wishart shrinkage toward a scaled identity,
``regcov.m``). The SDF coefficients solve ``b = (X + gamma I)^-1 y``. The L2
penalty is expressed through ``kappa`` (the prior's root expected maximum
squared Sharpe ratio, annualized)::

    gamma = freq * trace(X) / (T * kappa**2)        # freq = 252 for daily data

so a large kappa means little shrinkage. ``freq`` is only used to annualize
that mapping and Sharpe ratios; coefficients themselves are in per-period units.
Standard errors are ``sqrt(diag((X + gamma I)^-1) / T)`` and t-statistics are
``b / se``.

Cross-validation uses contiguous k-fold partitions (financial returns are
persistent, so random folds leak). The penalty inside CV folds is scaled by
``1 / (1 - 1/k)`` because the training sample is shorter. The out-of-sample
objective is the cross-sectional R^2 ``1 - |X_test b - y_test|^2 / |y_test|^2``,
with standard error ``std(folds, ddof=0) / sqrt(k)``.

Dual penalty (L1 and L2): transform to ``X1 = X^(1/2)`` and ``y1 = X^(-1/2) y``
and run LARS-EN on ``(X1, y1)`` with L2 weight ``gamma``, stopping once
``n_nonzero`` coefficients are active (``elasticnet_sdf_HJdist.m``). With no L1
constraint this reproduces the L2 solution exactly.

Market and volatility adjustment follow the authors' defaults for constant-
leverage anomaly portfolios: unconditional de-marketing with betas estimated
on the training sample, and no volatility rescaling (``devol`` is available
for portfolios that are not constant-leverage).
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from returns_table import MARKET_COLUMN, complete_cases, portfolio_columns

FREQ_DAILY = 252
DEFAULT_KFOLD = 3
DEFAULT_GRIDSIZE = 100
MIN_KAPPA = 0.01
# Coefficients are "stable" when they change by < 1% on average between
# penalties that differ by a factor of 2 (authors' rule for the grid's top end).
COEFFICIENT_STABILITY_THRESHOLD = 0.01


# --------------------------------------------------------------------------
# Moments and preprocessing
# --------------------------------------------------------------------------
def regularized_covariance(returns):
    """Covariance with the flat-Wishart prior shrinkage of ``regcov.m``."""
    returns = np.asarray(returns, dtype=float)
    n_obs, n_assets = returns.shape
    sample = np.atleast_2d(np.cov(returns, rowvar=False, ddof=1))
    weight = n_assets / (n_assets + n_obs)
    target = np.trace(sample) / n_assets * np.eye(n_assets)
    return weight * target + (1 - weight) * sample


def estimate_betas(returns, market):
    """OLS market betas (with an intercept) of each column of ``returns``."""
    design = np.column_stack((np.ones(len(market)), market))
    return np.linalg.lstsq(design, returns, rcond=None)[0][1]


def demarket(returns, market, betas=None):
    """Remove market exposure; returns ``(residuals, betas)``.

    Betas are estimated unless given (use the training-sample betas for any
    held-out sample, as the authors do). The intercept is *not* removed: the
    mean return is the signal the estimator prices.
    """
    returns = np.asarray(returns, dtype=float)
    market = np.asarray(market, dtype=float)
    if betas is None:
        betas = estimate_betas(returns, market)
    return returns - np.outer(market, betas), betas


def devol(returns, market):
    """Rescale each column to the market's standard deviation (not the default)."""
    returns = np.asarray(returns, dtype=float)
    return returns / returns.std(axis=0, ddof=1) * np.std(market, ddof=1)


def pc_rotation(returns):
    """Eigenvector matrix ``Q`` of the regularized covariance, largest PC first.

    Rotate with ``returns @ Q``. Estimate ``Q`` on training data only and apply
    the same ``Q`` to any held-out sample.
    """
    eigenvalues, eigenvectors = np.linalg.eigh(regularized_covariance(returns))
    return eigenvectors[:, np.argsort(eigenvalues)[::-1]]


# --------------------------------------------------------------------------
# L2 estimator and kappa grid
# --------------------------------------------------------------------------
def kappa_to_penalty(kappa, covariance, n_obs, freq=FREQ_DAILY):
    """L2 penalty ``gamma = freq * trace(X) / (T * kappa^2)``."""
    return freq * np.trace(covariance) / n_obs / np.asarray(kappa, dtype=float) ** 2


def l2_coefficients(covariance, mean, penalty, n_obs=None):
    """Solve ``b = (X + penalty I)^-1 y``; also return standard errors if ``n_obs``.

    Returns ``b`` alone when ``n_obs`` is None, else ``(b, se)``.
    """
    penalized = covariance + penalty * np.eye(len(mean))
    if n_obs is None:
        return np.linalg.solve(penalized, mean)
    inverse = np.linalg.inv(penalized)
    return inverse @ mean, np.sqrt(np.diag(inverse) / n_obs)


def kappa_grid(covariance, mean, n_obs, freq=FREQ_DAILY, gridsize=DEFAULT_GRIDSIZE):
    """Log-spaced kappas from where coefficients stabilize down to 0.01.

    The top end is the largest power of two at which coefficients still change
    by more than 1% on average when kappa doubles (``SCS_L2est.m``).
    """
    kappas = 2.0 ** np.arange(21)
    paths = np.column_stack(
        [
            l2_coefficients(covariance, mean, kappa_to_penalty(k, covariance, n_obs, freq))
            for k in kappas
        ]
    )
    change = np.mean(np.abs(np.diff(paths, axis=1)) / (1 + np.abs(paths[:, :-1])), axis=0)
    changing = np.flatnonzero(change > COEFFICIENT_STABILITY_THRESHOLD)
    if changing.size == 0:
        raise ValueError("Could not find a useful upper kappa bound from the coefficient path.")
    upper = 2.0 ** changing[-1]
    if upper <= MIN_KAPPA:
        raise ValueError("The kappa range is too small to search.")
    return np.logspace(np.log10(upper), np.log10(MIN_KAPPA), gridsize)


# --------------------------------------------------------------------------
# Cross-validation
# --------------------------------------------------------------------------
def contiguous_folds(n_obs, kfold):
    """Contiguous test-index folds; the last fold takes the remainder."""
    size = n_obs // kfold
    folds = [np.arange(i * size, (i + 1) * size) for i in range(kfold - 1)]
    folds.append(np.arange((kfold - 1) * size, n_obs))
    return folds


def cross_sectional_r2(fitted, target):
    """``1 - |fitted - target|^2 / |target|^2`` (the authors' CSR2 objective)."""
    return 1 - np.sum((fitted - target) ** 2) / np.sum(target**2)


@dataclass(frozen=True)
class CVResult:
    """Cross-validation results along the kappa grid.

    ``oos_r2``/``is_r2`` are fold averages; ``oos_r2_folds`` is kappas x folds;
    ``oos_sharpe`` is the annualized Sharpe ratio of the pooled out-of-fold MVE
    portfolio return. ``best_index`` maximizes ``oos_r2``.
    """

    kappas: np.ndarray
    oos_r2: np.ndarray
    oos_r2_se: np.ndarray
    is_r2: np.ndarray
    oos_r2_folds: np.ndarray
    oos_sharpe: np.ndarray
    best_index: int

    @property
    def best_kappa(self):
        return float(self.kappas[self.best_index])


def _fold_moments(returns, folds):
    """Per-fold training/test moments (regularized covariance and mean)."""
    n_obs = len(returns)
    out = []
    for test_idx in folds:
        mask = np.ones(n_obs, dtype=bool)
        mask[test_idx] = False
        train, test = returns[mask], returns[test_idx]
        out.append(
            {
                "train_cov": regularized_covariance(train),
                "train_mean": train.mean(axis=0),
                "test_cov": regularized_covariance(test),
                "test_mean": test.mean(axis=0),
                "test_returns": test,
            }
        )
    return out


def cross_validate_l2(
    returns, kappas, kfold=DEFAULT_KFOLD, freq=FREQ_DAILY
):
    """Contiguous k-fold cross-validation of the L2 estimator along ``kappas``."""
    returns = np.asarray(returns, dtype=float)
    n_obs = len(returns)
    full_cov = regularized_covariance(returns)
    penalties = kappa_to_penalty(kappas, full_cov, n_obs, freq) / (1 - 1 / kfold)
    folds = contiguous_folds(n_obs, kfold)
    moments = _fold_moments(returns, folds)

    oos = np.empty((len(kappas), kfold))
    ins = np.empty((len(kappas), kfold))
    pooled = [[] for _ in kappas]
    for k, m in enumerate(moments):
        eigenvalues, eigenvectors = np.linalg.eigh(m["train_cov"])
        projected = eigenvectors.T @ m["train_mean"]
        for i, penalty in enumerate(penalties):
            b = eigenvectors @ (projected / (eigenvalues + penalty))
            oos[i, k] = cross_sectional_r2(m["test_cov"] @ b, m["test_mean"])
            ins[i, k] = cross_sectional_r2(m["train_cov"] @ b, m["train_mean"])
            pooled[i].append(m["test_returns"] @ b)
    sharpe = np.array(
        [np.sqrt(freq) * np.concatenate(p).mean() / np.concatenate(p).std(ddof=1) for p in pooled]
    )
    mean_oos = oos.mean(axis=1)
    return CVResult(
        kappas=np.asarray(kappas, dtype=float),
        oos_r2=mean_oos,
        oos_r2_se=oos.std(axis=1, ddof=0) / np.sqrt(kfold),
        is_r2=ins.mean(axis=1),
        oos_r2_folds=oos,
        oos_sharpe=sharpe,
        best_index=int(np.argmax(mean_oos)),
    )


# --------------------------------------------------------------------------
# Full L2 estimate
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class L2Estimate:
    """L2 estimate at the cross-validated optimal kappa."""

    coefficients: pd.DataFrame  # columns: portfolio, coefficient, se, t_stat, abs_t
    kappa: float
    penalty: float
    cv: CVResult
    n_obs: int
    max_sharpe_sq: float


def estimate_l2(
    returns,
    market,
    names,
    freq=FREQ_DAILY,
    kfold=DEFAULT_KFOLD,
    gridsize=DEFAULT_GRIDSIZE,
    betas=None,
    rotate_pcs=False,
    kappas=None,
):
    """Fit the L2 SDF with CV-chosen kappa on ``returns`` (T x N arrays).

    Market exposure is removed with ``betas`` (estimated on ``returns`` if not
    given). With ``rotate_pcs`` the returns are rotated into principal
    components first and ``names`` are replaced by ``PC1, PC2, ...``.
    """
    returns = np.asarray(returns, dtype=float)
    market = np.asarray(market, dtype=float)
    if not (np.isfinite(returns).all() and np.isfinite(market).all()):
        raise ValueError("Returns and market must be finite (use complete cases).")
    if np.var(market) == 0:
        raise ValueError("Market returns must have nonzero variance.")
    if len(returns) // kfold < 2:
        raise ValueError("Each contiguous validation fold needs at least two rows.")
    residuals, _ = demarket(returns, market, betas)
    names = list(names)
    if rotate_pcs:
        residuals = residuals @ pc_rotation(residuals)
        names = [f"PC{i + 1}" for i in range(residuals.shape[1])]

    n_obs, n_assets = residuals.shape
    covariance = regularized_covariance(residuals)
    mean = residuals.mean(axis=0)
    if kappas is None:
        kappas = kappa_grid(covariance, mean, n_obs, freq, gridsize)
    cv = cross_validate_l2(residuals, kappas, kfold, freq)
    penalty = float(kappa_to_penalty(cv.best_kappa, covariance, n_obs, freq))
    b, se = l2_coefficients(covariance, mean, penalty, n_obs)
    table = pd.DataFrame(
        {"portfolio": names, "coefficient": b, "se": se, "t_stat": b / se, "abs_t": np.abs(b / se)}
    )
    table = table.sort_values("abs_t", ascending=False, kind="stable", ignore_index=True)
    return L2Estimate(
        coefficients=table,
        kappa=cv.best_kappa,
        penalty=penalty,
        cv=cv,
        n_obs=n_obs,
        max_sharpe_sq=float(freq * mean @ np.linalg.pinv(covariance) @ mean),
    )


def estimate_l2_table(table, **kwargs):
    """Run :func:`estimate_l2` on a validated returns table (complete cases only).

    Dates with a missing portfolio return *or a missing market return* are dropped
    before estimation (the market return is needed to remove market exposure).
    """
    table = complete_cases(table, include_market=True)
    ports = portfolio_columns(table)
    return estimate_l2(
        table[ports].to_numpy(float), table[MARKET_COLUMN].to_numpy(float), ports, **kwargs
    )


# --------------------------------------------------------------------------
# Dual penalty (L1 + L2)
# --------------------------------------------------------------------------
def _symmetric_power_pair(covariance):
    """Return ``(X^(1/2), X^(-1/2))`` via eigendecomposition (pseudo-inverse)."""
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    eigenvalues = np.clip(eigenvalues, 0, None)
    tol = max(covariance.shape) * np.finfo(float).eps * eigenvalues.max()
    keep = eigenvalues > tol
    root = (eigenvectors * np.sqrt(eigenvalues)) @ eigenvectors.T
    inv_root = (eigenvectors[:, keep] / np.sqrt(eigenvalues[keep])) @ eigenvectors[:, keep].T
    return root, inv_root


def l1l2_path(covariance, mean, l2_penalty):
    """Full elastic-net coefficient path (N x knots) for the SDF problem.

    Naive elastic net on ``X1 = X^(1/2)``, ``y1 = X^(-1/2) y`` with L2 weight
    ``l2_penalty`` and no centering or scaling, computed by LARS on the
    augmented data ``[X1; sqrt(delta) I]``, ``[y1; 0]`` (Zou and Hastie 2005).
    """
    from sklearn.linear_model import lars_path

    n = len(mean)
    root, inv_root = _symmetric_power_pair(covariance)
    augmented_x = np.vstack([root, np.sqrt(l2_penalty) * np.eye(n)])
    augmented_y = np.concatenate([inv_root @ mean, np.zeros(n)])
    _, _, coefs = lars_path(augmented_x, augmented_y, method="lasso", max_iter=8 * n)
    return coefs


def coefficients_with_n_nonzero(path, n_nonzero):
    """First point on the path with at least ``n_nonzero`` active coefficients."""
    counts = np.count_nonzero(path, axis=0)
    hits = np.flatnonzero(counts >= abs(n_nonzero))
    return path[:, hits[0] if hits.size else path.shape[1] - 1]


def l1l2_selection_order(covariance, mean, l2_penalty):
    """Order in which factors enter the dual-penalty path (0-based column indices).

    Factors that are dropped and re-enter appear once, at their first entry.
    """
    from sklearn.linear_model import lars_path

    n = len(mean)
    root, inv_root = _symmetric_power_pair(covariance)
    augmented_x = np.vstack([root, np.sqrt(l2_penalty) * np.eye(n)])
    augmented_y = np.concatenate([inv_root @ mean, np.zeros(n)])
    _, active, _ = lars_path(augmented_x, augmented_y, method="lasso", max_iter=8 * n)
    return [int(i) for i in active]


def l1l2_coefficients(covariance, mean, l2_penalty, n_nonzero):
    """Dual-penalty SDF coefficients with (at least) ``n_nonzero`` active factors."""
    return coefficients_with_n_nonzero(l1l2_path(covariance, mean, l2_penalty), n_nonzero)


def sparsity_grid(n_assets, size=150):
    """Numbers of active coefficients to try: unique rounded log grid ``1..N-1``."""
    return np.unique(np.round(np.logspace(0, np.log10(max(n_assets - 1, 1)), size))).astype(int)


@dataclass(frozen=True)
class L1L2CVResult:
    """CV surface over (kappa, number of nonzero coefficients)."""

    kappas: np.ndarray
    n_nonzero: np.ndarray
    oos_r2: np.ndarray  # kappas x n_nonzero (fold average)
    oos_r2_se: np.ndarray
    oos_sharpe: np.ndarray  # annualized, pooled out-of-fold MVE return
    best_kappa_index: int
    best_nonzero_index: int

    @property
    def best_kappa(self):
        return float(self.kappas[self.best_kappa_index])

    @property
    def best_n_nonzero(self):
        return int(self.n_nonzero[self.best_nonzero_index])


def cross_validate_l1l2(
    returns, kappas, n_nonzero=None, kfold=DEFAULT_KFOLD, freq=FREQ_DAILY
):
    """CV of the dual-penalty estimator over a kappa x sparsity grid."""
    returns = np.asarray(returns, dtype=float)
    n_obs, n_assets = returns.shape
    n_nonzero = sparsity_grid(n_assets) if n_nonzero is None else np.asarray(n_nonzero)
    full_cov = regularized_covariance(returns)
    penalties = kappa_to_penalty(kappas, full_cov, n_obs, freq) / (1 - 1 / kfold)
    moments = _fold_moments(returns, contiguous_folds(n_obs, kfold))
    surface = np.empty((len(kappas), len(n_nonzero), kfold))
    sharpe = np.empty((len(kappas), len(n_nonzero)))
    for i, penalty in enumerate(penalties):
        pooled = [[] for _ in n_nonzero]
        for k, m in enumerate(moments):
            path = l1l2_path(m["train_cov"], m["train_mean"], penalty)
            for j, count in enumerate(n_nonzero):
                b = coefficients_with_n_nonzero(path, count)
                surface[i, j, k] = cross_sectional_r2(m["test_cov"] @ b, m["test_mean"])
                pooled[j].append(m["test_returns"] @ b)
        for j in range(len(n_nonzero)):
            z = np.concatenate(pooled[j])
            std = z.std(ddof=1)
            sharpe[i, j] = np.sqrt(freq) * z.mean() / std if std > 0 else np.nan
    mean_surface = surface.mean(axis=2)
    best_i, best_j = np.unravel_index(np.argmax(mean_surface), mean_surface.shape)
    return L1L2CVResult(
        kappas=np.asarray(kappas, dtype=float),
        n_nonzero=n_nonzero,
        oos_r2=mean_surface,
        oos_r2_se=surface.std(axis=2, ddof=0) / np.sqrt(kfold),
        oos_sharpe=sharpe,
        best_kappa_index=int(best_i),
        best_nonzero_index=int(best_j),
    )


# --------------------------------------------------------------------------
# Level shrinkage (Pastor and Stambaugh 2000; prior with eta = 1)
# --------------------------------------------------------------------------
def level_shrinkage_factor(root_expected_sr2, n_assets, n_obs, freq=FREQ_DAILY):
    """Posterior scaling ``1 / (1 + gamma)`` of the unshrunk SDF under the eta = 1 prior.

    With ``mu ~ N(0, c Sigma)`` the expected maximal squared Sharpe ratio is
    ``freq * N * c``, so ``c = x^2 / (freq * N)`` for a prior root expected SR^2
    ``x`` (the x-axis of Fig. 4a), and the posterior mean of ``mu`` is the
    sample mean scaled by ``1 / (1 + gamma)`` with ``gamma = 1 / (c T)`` and
    ``T`` the number of observations. ``gamma`` here is dimensionless, unlike
    the eigenvalue-scale L2 penalty of the eta = 2 prior. ``n_obs`` should be
    the size of the sample the coefficients are estimated on.
    """
    x = np.asarray(root_expected_sr2, dtype=float)
    return 1.0 / (1.0 + freq * n_assets / (x**2 * n_obs))


def cross_validate_level_shrinkage(returns, x_grid, kfold=DEFAULT_KFOLD, freq=FREQ_DAILY):
    """CV of level-only shrinkage ``b = s(x) * X^-1 y`` over a prior ``x`` grid.

    ``x_grid`` is the prior root expected SR^2 (the x-axis of Fig. 4a);
    ``s(x)`` comes from :func:`level_shrinkage_factor`, evaluated with each
    fold's training sample size. Returns ``(oos_r2, oos_r2_se)``.
    """
    returns = np.asarray(returns, dtype=float)
    n_obs, n_assets = returns.shape
    moments = _fold_moments(returns, contiguous_folds(n_obs, kfold))
    oos = np.empty((len(x_grid), kfold))
    for k, m in enumerate(moments):
        unshrunk = np.linalg.solve(m["train_cov"], m["train_mean"])
        n_train = n_obs - len(m["test_returns"])
        for i, x in enumerate(x_grid):
            b = level_shrinkage_factor(x, n_assets, n_train, freq) * unshrunk
            oos[i, k] = cross_sectional_r2(m["test_cov"] @ b, m["test_mean"])
    return oos.mean(axis=1), oos.std(axis=1, ddof=0) / np.sqrt(kfold)
