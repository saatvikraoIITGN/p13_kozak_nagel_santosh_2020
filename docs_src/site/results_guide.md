# Results Guide

This page maps the project's results to the report and to the pages of this
site. Results are grouped in the order of the report:
**1. Data validation, 2. Replication, 3. Updated results, 4. Extension,
5. Robustness.** The report (`reports/report.pdf`) holds every table with its
caption and the discussion; this site adds the underlying data and the
interactive charts.

Two kinds of data are used throughout:

- **Reference data**: the authors' posted portfolios (public, ending in 2017).
  Replication results on reference data differ from the paper only because of
  our code.
- **Own build**: portfolios we construct from CRSP and Compustat through 2025.
  The update and the extension need these, and so do the parts of the paper
  (Table 3, rows 2 and 3 of Table 4) whose portfolios the authors do not post.

Every comparison with the paper uses a tolerance fixed before any result was
computed. Results that miss a tolerance are reported as misses, not tuned away.

**Where to find things on this site.** Use the *Dataframes* and *Charts* pages
in the left navigation. Entry names start with the section they belong to
("Validation:", "Replication:", "Update:", "Extension:", "Robustness:") and
are listed in that order. Static figures are shown on this page.
Tables that are not registered as dataframes (see the end of this page) are in
the report and in `_output/`.

---

## 1. Data validation

Checks of the rebuilt data against independent sources, with tolerances fixed in
advance. Each check is reported as passed or failed.

| Result | Where |
|---|---|
| Market return, trading-day coverage, sample filter (pass/fail table), sample attrition table | Report, Data Validation; `_output/validation_results`, `_output/validation_sample_attrition` |
| Eligible stocks over time (figure below) | This page; report, Data Validation |
| Own-build vs posted anomaly portfolios | Dataframe **Validation: 50 anomalies vs posted** |

![Number of eligible stocks over time](figures/validation_eligible_stocks.png)

*Eligible stocks over time after the sample filters (snapshot of
`_output/validation_eligible_stocks.png`).*

## 2. Replication

Reference-data replication of the paper's exhibits, then the own-build partial
replications.

| Exhibit | Where |
|---|---|
| Figure 2, FF25 warm-up | Charts **Replication: Figure 2a** and **Figure 2b**; dataframes **Replication: Figure 2a data** and **Figure 2b data** |
| Table 1(a), the largest SDF coefficients | Dataframe **Replication: Table 1(a)**; notebook *01_tour* walks through it |
| Table 1(b), Figures 3 and 4 and the checks against the paper | Report, Replication; `_output/table_1b_replication`, `_output/replication_figure_checks` |
| Table 3 (own build, partial replication) | Dataframes **Replication: Table 3(a)** and **Replication: Table 3(b)** |
| Table 4, row 1 (reference data) | Report, Replication; `_output/table_4_replication` |
| Table 4, rows 2 and 3 (own build) | Dataframes **Replication: Table 4, WFR row** and **Replication: Table 4, interaction row** |

The shrinkage path on the authors' 50 portfolios (Figures 3 and 4, snapshots of
`_output/`):

| | |
|---|---|
| ![Figure 4a: L2 model selection](figures/fig4a_l2_model_selection.png) | ![Figure 4b: sparsity](figures/fig4b_sparsity.png) |
| ![Figure 3: dual penalty](figures/fig3_dual_penalty_oos_r2.png) | ![Out-of-sample Sharpe along the L2 path](figures/fig_oos_sharpe_l2.png) |

## 3. Updated results

The same exhibits re-estimated on the own-build portfolios, with the paper's
estimation sample and with data through 2025. The posted data end in 2017, so
only the own build can be updated.

| Result | Where |
|---|---|
| Table 3(a) and 3(b) through 2025 | Dataframes **Update: Table 3(a)** and **Update: Table 3(b)** |
| Shrinkage path through 2025 | Dataframe **Update: shrinkage path**; figures below |
| Table 4 and Table 1 through 2025 | Report, Update; `_output/update_table_4`, `_output/update_table_1` |

| | |
|---|---|
| ![Updated Figure 4a](figures/update_fig4a_l2_model_selection.png) | ![Updated Figure 4b](figures/update_fig4b_sparsity.png) |
| ![Updated Figure 3](figures/update_fig3_dual_penalty_oos_r2.png) | ![Updated Sharpe along the L2 path](figures/update_fig_oos_sharpe_l2.png) |

## 4. Extension: fixed versus rolling shrinkage

The agreed extension (see the README): does re-choosing the shrinkage
parameter every month beat fixing it once, especially around COVID-19? The
design was frozen before any result (`src/extension_spec.py`); a window counts
as a win for the rolling arm only if it is better on both out-of-sample
R-squared and Sharpe ratio.

| Result | Where |
|---|---|
| Out-of-sample R-squared and Sharpe by arm and window, with verdicts | Dataframe **Extension: results by window** |
| Kappa chosen each month | Chart **Extension: monthly kappa (chart)** and dataframe **Extension: monthly kappa (data)** |

## 5. Robustness

| Result | Where |
|---|---|
| Same comparison on the 35 anomalies built before the switch to 50 | Dataframe **Robustness: 35-anomaly set** |
| Window length, re-estimation frequency, well-matched anomalies only | Dataframe **Robustness: design variants** |

---

## Not registered as site dataframes

ChartBook registers parquet dataframes and HTML charts. These results exist as
`.tex` and `.csv` in `_output/` and appear in the report, but have no page of
their own here: validation results and sample attrition, Table 1(b), the
figure-versus-paper checks, Table 4 row 1, and the update of Tables 1 and 4.
