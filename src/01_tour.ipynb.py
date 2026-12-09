# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Tour: Shrinking the Cross-Section
#
# This notebook walks through the data and the main estimate of the project,
# using only the authors' posted portfolios, so it runs from a clean clone
# with no WRDS account (`doit pull:kozak` downloads the data).
#
# 1. The data: the authors' 50 daily anomaly portfolios.
# 2. The method: an SDF whose coefficients are shrunk toward zero, with the
#    strength of shrinkage $\kappa$ chosen by cross-validation.
# 3. The result: the cross-validated fit as a function of $\kappa$, and the
#    largest SDF factors compared with Table 1(a) of the paper.
#
# The report and the ChartBook site cover the rest: our rebuilt portfolios,
# the update through 2024, and the fixed-vs-rolling extension.

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import scs_estimator as se
from pull_kozak_data import ANOMALY_DAILY_FILE, kozak_dir
from reference_portfolios import load_author_anomaly_portfolios
from table_1a import compare_table_1a, estimate_table_1a

portfolios = load_author_anomaly_portfolios(kozak_dir() / ANOMALY_DAILY_FILE)
anomalies = [c for c in portfolios.columns if c.startswith("r_")]
print(f"{len(portfolios):,} days, {portfolios['date'].min():%Y-%m-%d} to {portfolios['date'].max():%Y-%m-%d}")
print(f"{len(anomalies)} anomaly portfolios plus the market excess return (rme)")

# %% [markdown]
# ## 1. The data
#
# Each column is the daily return of a long-short portfolio that weights
# stocks by the cross-sectional rank of one characteristic (value, momentum,
# profitability, ...). The authors scale every portfolio to the market's
# volatility, so the columns are directly comparable.

# %%
summary = pd.DataFrame(
    {
        "mean (%/yr)": portfolios[anomalies].mean() * 252 * 100,
        "vol (%/yr)": portfolios[anomalies].std() * np.sqrt(252) * 100,
    }
)
summary["Sharpe"] = summary["mean (%/yr)"] / summary["vol (%/yr)"]
summary.sort_values("Sharpe", ascending=False).round(2).head(10)

# %%
dates = pd.to_datetime(portfolios["date"])
best = summary["Sharpe"].abs().sort_values(ascending=False).index[:4]
fig, ax = plt.subplots(figsize=(9, 4.5))
for column in best:
    ax.plot(dates, portfolios[column].cumsum(), label=column[2:])
ax.plot(dates, portfolios["rme"].cumsum(), color="black", linewidth=1, label="market (rme)")
ax.set_ylabel("Cumulative return (sum of daily returns)")
ax.set_title("The four anomalies with the largest |Sharpe ratio|, and the market")
ax.legend(frameon=False)
fig.tight_layout()

# %% [markdown]
# ## 2. The method
#
# The SDF is $m_t = 1 - b'F_t$ with $F_t$ the market-neutral anomaly returns.
# The estimate is $\hat b = (\Sigma + \gamma I)^{-1}\bar\mu$: a ridge
# regression of mean returns on covariances. The penalty is
# $\gamma = \mathrm{tr}(\Sigma)/(\kappa^2 T)$, so $\kappa$ is the prior's
# root expected maximum squared Sharpe ratio: a small $\kappa$ shrinks hard,
# a large one barely at all. $\kappa$ is chosen by 3-fold contiguous
# cross-validation on the out-of-sample cross-sectional $R^2$.

# %%
estimate = estimate_table_1a(portfolios)
print(f"Cross-validated kappa: {estimate.kappa:.3f}")
print(f"Out-of-sample R^2 at that kappa: {estimate.cv_r2:.3f}")

# %%
returns = portfolios[anomalies].to_numpy(float)
market = portfolios["rme"].to_numpy(float)
residuals, _ = se.demarket(returns, market)
covariance = se.regularized_covariance(residuals)
grid = se.kappa_grid(covariance, residuals.mean(axis=0), len(residuals), se.FREQ_DAILY)
cv = se.cross_validate_l2(residuals, grid, freq=se.FREQ_DAILY)

fig, ax = plt.subplots(figsize=(7, 4.5))
ax.semilogx(grid, cv.oos_r2, label="out-of-sample (CV)")
ax.semilogx(grid, cv.is_r2, "--", label="in-sample")
ax.axvline(estimate.kappa, color="grey", linestyle=":", label=f"chosen kappa = {estimate.kappa:.2f}")
ax.set_xlabel(r"$\kappa$ (less shrinkage to the right)")
ax.set_ylabel(r"cross-sectional $R^2$")
ax.set_ylim(-0.5, 1.0)
ax.legend(frameon=False)
ax.set_title("In-sample fit always improves with less shrinkage; out-of-sample fit peaks")
fig.tight_layout()

# %% [markdown]
# ## 3. The largest SDF factors, against Table 1(a) of the paper
#
# The comparison uses tolerances that were committed before any result was
# computed (`replication_tolerances.py`). Matching here is what shows that the
# Python port reproduces the authors' method.

# %%
comparison = compare_table_1a(estimate)
print(f"Top-factor overlap with the paper: {comparison.top_factor_overlap} of 11")
print(f"Within the pre-set tolerances: {'yes' if comparison.passed else 'no'}")
comparison.rows[
    ["paper_label", "coefficient_paper", "coefficient_estimated", "abs_t_paper", "abs_t_estimated", "within_tolerance"]
].round(2)
