"""Walk-forward engine for the extension: fixed vs rolling shrinkage.

The two arms differ ONLY in how the L2 penalty is chosen at each
re-estimation date; everything else (data, market-beta removal, moments,
coefficient formula, evaluation days) is identical.

- ``rolling``: kappa is re-chosen by contiguous k-fold cross-validation on the
  training data available at that date.
- ``fixed_kappa``: kappa is chosen once by cross-validation on the baseline
  training sample (data up to ``spec.baseline_train_end``) and held constant.
  The penalty gamma still moves with tr(Sigma) and T, as the formula implies.
- ``fixed_gamma`` (robustness arm): the baseline penalty gamma itself is held
  constant, so the implied kappa moves when volatility moves.

Timeline. Re-estimation blocks are ``spec.reestimation_months`` calendar months
long, starting with the first month after ``baseline_train_end``. For a block
that starts on date ``s``, the model is fit on training rows with date ``< s``
(expanding, or the last ``rolling_window_months`` months before ``s``) and the
fitted SDF is applied to the rows of the block. Nothing dated on or after ``s``
enters the fit: betas, covariance, means, the kappa grid and the CV all use the
training rows only. ``test_walk_forward.py`` checks this by changing the future
and confirming that earlier output does not move.

Outputs are daily out-of-sample SDF portfolio returns for each arm and the
chosen kappa/gamma per block. Evaluation (R^2, Sharpe, windows) is separate.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

import scs_estimator as se
from extension_spec import EXTENSION
from returns_table import MARKET_COLUMN, complete_cases, portfolio_columns

ARMS = ("rolling", "fixed_kappa", "fixed_gamma")


@dataclass(frozen=True)
class WalkForwardResult:
    """Output of :func:`walk_forward`.

    Attributes
    ----------
    oos_returns
        Daily out-of-sample SDF portfolio return ``r_t' b`` (market-demeaned
        returns, training betas), one column per arm.
    oos_residuals
        Out-of-sample market-adjusted asset returns (training betas), days x assets.
        Needed to compute cross-sectional R^2 on any evaluation window.
    path
        One row per block: start date, training rows, and for each arm the
        kappa and gamma used.
    """

    oos_returns: pd.DataFrame
    oos_residuals: pd.DataFrame
    path: pd.DataFrame


def block_starts(index, train_end, months):
    """First date of each re-estimation block after ``train_end``.

    Blocks are ``months`` calendar months long, aligned to the first month that
    has data after ``train_end``.
    """
    later = index[index > pd.Timestamp(train_end)]
    if len(later) == 0:
        raise ValueError("No dates after the baseline training end.")
    periods = later.to_period("M")
    month_number = (periods - periods[0]).map(lambda offset: offset.n)
    block = np.asarray(month_number) // months
    firsts = pd.Series(later, index=later).groupby(block).first()
    return list(firsts)


def _training_rows(index, start, window_type, window_months):
    """Boolean mask of the rows used to fit a block that starts on ``start``."""
    mask = index < start
    if window_type == "rolling":
        mask &= index >= start - pd.DateOffset(months=window_months)
    elif window_type != "expanding":
        raise ValueError(f"Unknown window type {window_type!r}.")
    return mask


def _check_no_look_ahead(index, train, test, start):
    """Fail loudly if a block's training rows are not all strictly before its test rows.

    The training mask is built to end before ``start``; this guard makes any
    future change that breaks that rule raise instead of silently leaking data.
    """
    if not train.any():
        raise ValueError(f"No training rows before the block starting {start:%Y-%m-%d}.")
    last_train = index[train].max()
    if last_train >= start or (test.any() and last_train >= index[test].min()):
        raise RuntimeError(
            f"Look-ahead: the block starting {start:%Y-%m-%d} trains on data up to {last_train:%Y-%m-%d}."
        )


def _fit(returns, market, penalty_rule, freq):
    """Fit the L2 SDF on training data under ``penalty_rule``.

    ``penalty_rule`` is ``("cv",)``, ``("kappa", value)`` or ``("gamma", value)``.
    Returns ``(coefficients, betas, kappa, gamma)``; for a gamma rule the kappa
    reported is the one implied by the training moments.
    """
    residuals, betas = se.demarket(returns, market)
    n_obs = len(residuals)
    covariance = se.regularized_covariance(residuals)
    mean = residuals.mean(axis=0)
    kind = penalty_rule[0]
    if kind == "cv":
        grid = se.kappa_grid(covariance, mean, n_obs, freq)
        kappa = se.cross_validate_l2(residuals, grid, freq=freq).best_kappa
        gamma = float(se.kappa_to_penalty(kappa, covariance, n_obs, freq))
    elif kind == "kappa":
        kappa = penalty_rule[1]
        gamma = float(se.kappa_to_penalty(kappa, covariance, n_obs, freq))
    elif kind == "gamma":
        gamma = penalty_rule[1]
        kappa = float(np.sqrt(freq * np.trace(covariance) / n_obs / gamma))
    else:
        raise ValueError(f"Unknown penalty rule {kind!r}.")
    return se.l2_coefficients(covariance, mean, gamma), betas, kappa, gamma


def walk_forward(table, spec=EXTENSION, freq=se.FREQ_DAILY, arms=ARMS):
    """Run the walk-forward comparison on a returns table (see module docstring)."""
    arms = tuple(arms)
    unknown = set(arms) - set(ARMS)
    if unknown:
        raise ValueError(f"Unknown arms: {sorted(unknown)}")
    if not arms or len(set(arms)) != len(arms):
        raise ValueError("Arms must be a non-empty list without duplicates.")
    if spec.window_type == "rolling" and not spec.rolling_window_months:
        raise ValueError("A rolling window needs rolling_window_months.")
    table = complete_cases(table, include_market=True).sort_index()
    names = portfolio_columns(table)
    index = table.index
    assets = table[names].to_numpy(float)
    market = table[MARKET_COLUMN].to_numpy(float)

    baseline = index <= pd.Timestamp(spec.baseline_train_end)
    if baseline.sum() < 3 * 2:
        raise ValueError("Too few rows in the baseline training sample.")
    _, _, kappa_0, gamma_0 = _fit(assets[baseline], market[baseline], ("cv",), freq)

    starts = block_starts(index, spec.baseline_train_end, spec.reestimation_months)
    rules = {
        "rolling": ("cv",),
        "fixed_kappa": ("kappa", kappa_0),
        "fixed_gamma": ("gamma", gamma_0),
    }
    pieces_returns, pieces_residuals, rows = [], [], []
    for number, start in enumerate(starts):
        end = starts[number + 1] if number + 1 < len(starts) else None
        train = _training_rows(index, start, spec.window_type, spec.rolling_window_months)
        test = index >= start
        if end is not None:
            test &= index < end
        _check_no_look_ahead(index, train, test, start)
        row = {"start": start, "n_train": int(train.sum()), "n_test": int(test.sum())}
        block = {}
        for arm in arms:
            b, betas, kappa, gamma = _fit(assets[train], market[train], rules[arm], freq)
            residuals, _ = se.demarket(assets[test], market[test], betas)
            block[arm] = residuals @ b
            row[f"{arm}_kappa"], row[f"{arm}_gamma"] = kappa, gamma
            if arm == arms[0]:
                pieces_residuals.append(pd.DataFrame(residuals, index=index[test], columns=names))
        pieces_returns.append(pd.DataFrame(block, index=index[test]))
        rows.append(row)
    return WalkForwardResult(
        oos_returns=pd.concat(pieces_returns),
        oos_residuals=pd.concat(pieces_residuals),
        path=pd.DataFrame(rows).set_index("start"),
    )
