# P13 Shrinking the Cross-Section


```{raw} html
<p class="cb-freshness">Code updated <time class="cb-relative-time" datetime="2026-12-10T04:46:04+00:00" title="2026-12-10 04:46 UTC">2026-12-10</time></p>
```


Last updated: {sub-ref}`today`



**Start with the [Results Guide](results_guide.md)**: every result by section (data
validation, replication, updated results, extension, robustness), with the
figures. **[Data Lineage](data_lineage.md)** shows which input produces which dataset. The full write-up is the report, `reports/report.pdf`.

```{toctree}
:maxdepth: 1
:caption: Project Notes

results_guide
data_lineage
project_overview
```



## Table of Contents

```{toctree}
:maxdepth: 1
:caption: Notebooks 📖
Tour: Shrinking the Cross-Section <cb/notebooks/p13/01_tour>
```



```{toctree}
:maxdepth: 1
:caption: Pipeline Charts 📈
cb/charts.md
```

```{postlist}
:format: "{title}"
```


```{toctree}
:maxdepth: 1
:caption: Pipeline Dataframes 📊
cb/dataframes/p13/s0_clean_anomaly50_characteristics.md
cb/dataframes/p13/s0_clean_anomaly50_market_cap.md
cb/dataframes/p13/s0_clean_daily_anomaly_characteristics.md
cb/dataframes/p13/s0_clean_industry_anomaly_characteristics.md
cb/dataframes/p13/s0_clean_share_anomaly_characteristics.md
cb/dataframes/p13/s0_clean_short_interest_characteristic.md
cb/dataframes/p13/s0_data_inventory.md
cb/dataframes/p13/s0_portfolio_anom50.md
cb/dataframes/p13/s0_portfolio_anom50inter.md
cb/dataframes/p13/s0_portfolio_wfr80.md
cb/dataframes/p13/s0_portfolio_wfr80inter.md
cb/dataframes/p13/s0_raw_compustat_annual.md
cb/dataframes/p13/s0_raw_compustat_annual_anomalies.md
cb/dataframes/p13/s0_raw_compustat_quarterly_anomalies.md
cb/dataframes/p13/s0_raw_compustat_short_interest.md
cb/dataframes/p13/s0_raw_crsp_comp_link.md
cb/dataframes/p13/s0_raw_crsp_daily.md
cb/dataframes/p13/s0_raw_crsp_dsi.md
cb/dataframes/p13/s0_raw_crsp_listing_dates.md
cb/dataframes/p13/s0_raw_crsp_monthly_ciz.md
cb/dataframes/p13/s0_raw_crsp_monthly_shares.md
cb/dataframes/p13/s0_raw_ff5_factors_daily.md
cb/dataframes/p13/s0_raw_ff_factors_daily.md
cb/dataframes/p13/s0_raw_ff_factors_monthly.md
cb/dataframes/p13/s0_raw_kozak_anomalies_daily.md
cb/dataframes/p13/s0_raw_kozak_ff25_daily.md
cb/dataframes/p13/s0_raw_kozak_ff_factors_daily.md
cb/dataframes/p13/s0_raw_wfr.md
cb/dataframes/p13/s1_validation_anomaly50.md
cb/dataframes/p13/s2_replication_fig2a_data.md
cb/dataframes/p13/s2_replication_fig2b_data.md
cb/dataframes/p13/s2_replication_table_1a.md
cb/dataframes/p13/s2_replication_table_3a.md
cb/dataframes/p13/s2_replication_table_3b.md
cb/dataframes/p13/s2_replication_table_4_row2_wfr.md
cb/dataframes/p13/s2_replication_table_4_row3_interactions.md
cb/dataframes/p13/s3_update_shrinkage_path.md
cb/dataframes/p13/s3_update_table_3a.md
cb/dataframes/p13/s3_update_table_3b.md
cb/dataframes/p13/s4_extension_kappa_path.md
cb/dataframes/p13/s4_extension_metrics.md
cb/dataframes/p13/s5_robustness_portfolio_set.md
cb/dataframes/p13/s5_robustness_variants.md
```









## Pipeline Specs
| Pipeline Name                   | P13 Shrinking the Cross-Section                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [p13](./index.md)              |
| Maintainer                      | Saatvik Rao               |
| Contributors                    | Saatvik Rao, Lena Nezamzadeh, Jake Schulgasser, Christo Ekimov |
| Repository                     | https://github.com/saatvikraoIITGN/p13_kozak_nagel_santosh_2020                  |
| Date of Last Code Update        | 2026-12-10 04:46:04 UTC           |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [p13:s0_clean_anomaly50_characteristics](cb/dataframes/p13/s0_clean_anomaly50_characteristics.md)<br>  [p13:s0_clean_anomaly50_market_cap](cb/dataframes/p13/s0_clean_anomaly50_market_cap.md)<br>  [p13:s0_clean_daily_anomaly_characteristics](cb/dataframes/p13/s0_clean_daily_anomaly_characteristics.md)<br>  [p13:s0_clean_industry_anomaly_characteristics](cb/dataframes/p13/s0_clean_industry_anomaly_characteristics.md)<br>  [p13:s0_clean_share_anomaly_characteristics](cb/dataframes/p13/s0_clean_share_anomaly_characteristics.md)<br>  [p13:s0_clean_short_interest_characteristic](cb/dataframes/p13/s0_clean_short_interest_characteristic.md)<br>  [p13:s0_data_inventory](cb/dataframes/p13/s0_data_inventory.md)<br>  [p13:s0_portfolio_anom50](cb/dataframes/p13/s0_portfolio_anom50.md)<br>  [p13:s0_portfolio_anom50inter](cb/dataframes/p13/s0_portfolio_anom50inter.md)<br>  [p13:s0_portfolio_wfr80](cb/dataframes/p13/s0_portfolio_wfr80.md)<br>  [p13:s0_portfolio_wfr80inter](cb/dataframes/p13/s0_portfolio_wfr80inter.md)<br>  [p13:s0_raw_compustat_annual](cb/dataframes/p13/s0_raw_compustat_annual.md)<br>  [p13:s0_raw_compustat_annual_anomalies](cb/dataframes/p13/s0_raw_compustat_annual_anomalies.md)<br>  [p13:s0_raw_compustat_quarterly_anomalies](cb/dataframes/p13/s0_raw_compustat_quarterly_anomalies.md)<br>  [p13:s0_raw_compustat_short_interest](cb/dataframes/p13/s0_raw_compustat_short_interest.md)<br>  [p13:s0_raw_crsp_comp_link](cb/dataframes/p13/s0_raw_crsp_comp_link.md)<br>  [p13:s0_raw_crsp_daily](cb/dataframes/p13/s0_raw_crsp_daily.md)<br>  [p13:s0_raw_crsp_dsi](cb/dataframes/p13/s0_raw_crsp_dsi.md)<br>  [p13:s0_raw_crsp_listing_dates](cb/dataframes/p13/s0_raw_crsp_listing_dates.md)<br>  [p13:s0_raw_crsp_monthly_ciz](cb/dataframes/p13/s0_raw_crsp_monthly_ciz.md)<br>  [p13:s0_raw_crsp_monthly_shares](cb/dataframes/p13/s0_raw_crsp_monthly_shares.md)<br>  [p13:s0_raw_ff5_factors_daily](cb/dataframes/p13/s0_raw_ff5_factors_daily.md)<br>  [p13:s0_raw_ff_factors_daily](cb/dataframes/p13/s0_raw_ff_factors_daily.md)<br>  [p13:s0_raw_ff_factors_monthly](cb/dataframes/p13/s0_raw_ff_factors_monthly.md)<br>  [p13:s0_raw_kozak_anomalies_daily](cb/dataframes/p13/s0_raw_kozak_anomalies_daily.md)<br>  [p13:s0_raw_kozak_ff25_daily](cb/dataframes/p13/s0_raw_kozak_ff25_daily.md)<br>  [p13:s0_raw_kozak_ff_factors_daily](cb/dataframes/p13/s0_raw_kozak_ff_factors_daily.md)<br>  [p13:s0_raw_wfr](cb/dataframes/p13/s0_raw_wfr.md)<br>  [p13:s1_validation_anomaly50](cb/dataframes/p13/s1_validation_anomaly50.md)<br>  [p13:s2_replication_fig2a_data](cb/dataframes/p13/s2_replication_fig2a_data.md)<br>  [p13:s2_replication_fig2b_data](cb/dataframes/p13/s2_replication_fig2b_data.md)<br>  [p13:s2_replication_table_1a](cb/dataframes/p13/s2_replication_table_1a.md)<br>  [p13:s2_replication_table_3a](cb/dataframes/p13/s2_replication_table_3a.md)<br>  [p13:s2_replication_table_3b](cb/dataframes/p13/s2_replication_table_3b.md)<br>  [p13:s2_replication_table_4_row2_wfr](cb/dataframes/p13/s2_replication_table_4_row2_wfr.md)<br>  [p13:s2_replication_table_4_row3_interactions](cb/dataframes/p13/s2_replication_table_4_row3_interactions.md)<br>  [p13:s3_update_shrinkage_path](cb/dataframes/p13/s3_update_shrinkage_path.md)<br>  [p13:s3_update_table_3a](cb/dataframes/p13/s3_update_table_3a.md)<br>  [p13:s3_update_table_3b](cb/dataframes/p13/s3_update_table_3b.md)<br>  [p13:s4_extension_kappa_path](cb/dataframes/p13/s4_extension_kappa_path.md)<br>  [p13:s4_extension_metrics](cb/dataframes/p13/s4_extension_metrics.md)<br>  [p13:s5_robustness_portfolio_set](cb/dataframes/p13/s5_robustness_portfolio_set.md)<br>  [p13:s5_robustness_variants](cb/dataframes/p13/s5_robustness_variants.md)<br>  |


**Build Commands:**
```
doit

```



## About this project

Replication, update, and extension of Kozak, Nagel, and Santosh (2020),
"Shrinking the cross-section," *Journal of Financial Economics* 135(2),
271-292 (FINM 32800 final project, group P13).

The paper builds a stochastic discount factor (SDF) from many anomaly
portfolios using a prior under which expected returns load on high-variance
principal components. The prior is a ridge (L2) penalty, optionally with an L1
penalty for sparsity, and the strength of shrinkage, kappa, is chosen by
cross-validation. We port the authors' MATLAB estimator
([github.com/serhiykozak/SCS](https://github.com/serhiykozak/SCS)) to tested
Python and show that it reproduces their published numbers.

What the pipeline produces:

1. **Anomaly portfolios built from raw CRSP and Compustat data** (WRDS): all 50
   of the paper's anomalies, their 1,375 interactions and powers, and the WRDS
   financial-ratio portfolios, compared with the authors' posted portfolios.
2. **Replication** of Table 1, Table 3, the cross-validated shrinkage path, and
   Table 4. Every comparison uses tolerances fixed before any result was
   computed (`src/replication_tolerances.py`), against the published values in
   `src/paper_values.py`. Results that miss a tolerance are reported as misses.
3. **Update**: the main results re-estimated with data through 2025.
4. **Extension**: fixed versus re-estimated shrinkage in a walk-forward test,
   with a focus on the COVID-19 period (see [Extension](#extension)).
5. **A LaTeX report** (`reports/report.pdf`) and a **ChartBook site**,
   published at
   <https://saatvikraoiitgn.github.io/p13_kozak_nagel_santosh_2020/>.

Two kinds of data are used, and the report keeps them apart:

- **Reference data**: the authors' own posted portfolios (public, end in 2017).
  The replication runs on these, so any difference from the paper comes from
  our code, not our data.
- **Own-build data**: the portfolios we construct from CRSP and Compustat
  through 2025. The update and the extension need these, because the posted
  data stop in 2017.

## Reproducing the project

Read this section first. There are two ways to use this repository, and they
need very different resources:

| | **A. Full reproduction** | **B. Rebuild the report and site from existing outputs** |
|---|---|---|
| What it does | Downloads the raw data, rebuilds every portfolio, reruns every estimate, then writes `_output/`, the report and the site | Recompiles the report PDF and the website from files that are already in `_output/` |
| Needs WRDS | Yes (CRSP, Compustat, WRDS financial ratios, Fama-French) | No |
| Needs LaTeX | Yes | Yes (report only) |
| Disk and time | See [Computational requirements](#computational-requirements) | Minutes |
| Changes numbers | Regenerates all of them | Never: it only re-typesets what exists |

**Important:** `_data/`, `_output/`, `docs/` and `reports/report.pdf` are
ignored by Git, so a fresh `git clone` contains **no** generated results. Path B
works only if you were given a copy of `_output/` (for example in the
submission archive). Without it, run path A, or the public-data subset in
step 4b below.

**Verification status.** The commands below were checked against the repository
(`dodo.py`, `src/settings.py`, `pyproject.toml`, `.env.example`): every task
name used here exists, the dependency graph in `dodo.py` has a producing task
for every input, and the report and the site both build from an existing
`_output/`. A complete run of path A from a clean clone **has not been
completed yet**.

### 1. Prerequisites

- **git** and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**.
  uv installs Python 3.12 (pinned in `.python-version`; `pyproject.toml`
  requires `==3.12.*`) and the exact package versions in `uv.lock`. You do not
  need to install Python yourself.
- **A LaTeX distribution with `latexmk` and `xelatex`**, to build the report
  ([MacTeX](https://tug.org/mactex/mactex-download.html),
  [TeX Live](https://tug.org/texlive/)). Check with `latexmk -v`.
- **A WRDS account** (path A only) with access to CRSP, Compustat, the Fama-French
  library and WRDS Financial Ratios (`wrdsapps_finratio_ccm`).
  Path B and step 4b need no account.
- Internet access (the authors' files are downloaded from GitHub; the ChartBook
  site loads a small script from a CDN when viewed).
- Tested on macOS (Apple silicon). Windows and Linux are listed as supported in
  `chartbook.toml` but were not re-tested for the submission.

### 2. Clone and install the environment

```bash
git clone https://github.com/saatvikraoIITGN/p13_kozak_nagel_santosh_2020.git
cd p13_kozak_nagel_santosh_2020
uv sync --locked
```
`--locked` fails if `uv.lock` does not match `pyproject.toml`, so you get exactly
the tested environment in `.venv`. Run every command from the project root
(the repository folder) through `uv run`, or activate the environment with
`source .venv/bin/activate` (Windows: `.venv\Scripts\activate`) and drop the
`uv run` prefix. `doit` must be started from the project root.

### 3. Configure credentials and directories (path A)

```bash
cp .env.example .env
```
Edit `.env` and replace `your_wrds_username` with your WRDS username:

```
WRDS_USERNAME=your_wrds_username
# DATA_DIR=_data        # optional: where pulled data is stored
```
- `.env` is ignored by Git. Never commit it or any password.
- No password goes in `.env`. On the first connection the `wrds` package asks
  for it and offers to save it in `~/.pgpass`.
- `DATA_DIR` defaults to `./_data` and `OUTPUT_DIR` to `./_output`; both are
  created by the first `doit` run (`uv run python src/settings.py` creates them
  on its own). The analysis dates (`START_DATE` 1960-01-01, `END_DATE`
  2025-12-31, the paper's sample boundaries) are committed in `src/settings.py`
  and **cannot** be changed from `.env` or the command line, so everyone builds
  the same sample.
- The data-pull code needs the network and your WRDS password at run time;
  nothing else needs credentials.

### 4a. Full reproduction (path A)

```bash
uv run doit list     # optional: shows every task
uv run doit          # runs everything, in dependency order
```
`uv run doit` runs every task except `publish_site`: it downloads the data,
builds the characteristics and portfolios, runs the data validation, the
replication, the update and the extension, writes every table and figure to
`_output/`, executes the tour notebook, compiles `reports/report.pdf`, builds
the ChartBook site into `docs/`, and runs the test suite (`run_pytest`). Later
runs only redo tasks whose inputs changed.

To run it in stages (the same tasks, in a sensible order):

```bash
uv run doit pull                         # the WRDS and public downloads the pipeline uses
uv run doit anomaly50_characteristics    # 50 anomaly characteristics
uv run doit table3_portfolios            # interaction portfolios (Table 3)
uv run doit validate_anomaly50 data_validation
uv run doit replication_table_1 replication_table_1a replication_table_3 \
            replication_table_4 replication_table_4_own ff25_warmup
uv run doit update_through_2025 update_table_3_and_path
uv run doit extension_outputs extension_robustness
uv run doit report_prose                 # the report's result-dependent sentences, from the saved outputs
uv run doit run_notebooks report_own_results data_catalog
uv run doit compile_latex_docs           # reports/report.pdf
# optional, not needed by the report: uv run doit paper_tables  (the paper's published values alone)
uv run doit build_chartbook_site         # docs/index.html
uv run doit run_pytest                   # or: uv run pytest
```
`doit` resolves dependencies itself, so you can also name only the last
task you want (for example `uv run doit compile_latex_docs`) and it will run
everything that task needs.

**Download only the data** (no analysis): `uv run doit pull pull_anomaly_inputs
pull_industry_mapping pull_wfr_inputs pull_ff_daily`.

Two optional downloads are **not** part of plain `uv run doit`:
`pull_optional:crsp_stock` (the CRSP monthly stock file and index) and
`pull_optional:ff49` (Ken French's 49-industry SIC ranges). No other task or
module reads their outputs (the anomaly characteristics use the daily CRSP files
and the industry mapping from `pull_industry_mapping`), so the results do not
need them. Run them by name if you want the files: `uv run doit pull_optional`.

### 4b. Public-data subset (no WRDS account)

```bash
uv run doit pull:kozak           # authors' posted portfolios + Fama-French files, no credentials
uv run doit ff25_warmup replication_table_1 replication_table_1a \
            replication_table_4 run_notebooks
uv run pytest
```
This reproduces Figure 2 (FF25 warm-up), Table 1(a) and 1(b), the Figure 3/4
shrinkage path, the first row of Table 4 and the tour notebook, all on the
authors' public data. Tests that need WRDS data are skipped, as in CI. It does
**not** produce the data validation, Table 3, the update or the extension, and
it cannot build the complete report or site.

### 5. Tests

```bash
uv run pytest                        # the unit tests
uv run pytest --doctest-modules      # also the doctests
```
Tests marked `reference_data` need the authors' files in `_data/kozak` and skip
if they are missing (run `uv run doit pull:kozak` first). With
`REQUIRE_REFERENCE_DATA=1` a missing file fails instead of skipping; CI sets
this. Tests that need WRDS data skip when the data are absent. CI runs the
public-data tests on every pull request (`.github/workflows/python_tests.yml`).

### 6. Rebuild the report and website from existing outputs (path B)

Use these commands, **not** `doit compile_latex_docs` or
`doit build_chartbook_site`: those tasks first rerun every task they depend on,
which means WRDS pulls and estimation if any input looks out of date. The
commands below only re-typeset existing files in `_output/` and do not touch
`_data/`.

```bash
# Optional shortcut. The estimation tasks already write every table the report
# reads (a test checks that each has exactly one producer), so a normal
# `uv run doit` needs no extra step. Use this only to re-typeset the Table 3,
# Table 4 and appendix .tex files from the saved CSVs in _output/ without
# rerunning any estimation or touching _data/:
uv run python src/render_report_tables.py

# Sentences of the report that depend on results (update and extension), generated from the saved
# outputs; run it if you changed the outputs, before compiling:
uv run python src/report_prose.py

# Report -> reports/report.pdf (two latexmk passes, as in dodo.py)
latexmk -xelatex -interaction=nonstopmode -halt-on-error -cd reports/report.tex
latexmk -xelatex -halt-on-error -c -cd reports/report.tex     # removes auxiliary files

# Website -> docs/index.html. First copy the static figures the Results Guide
# shows from _output/ into docs_src/site/figures/ (ignored by Git; `doit`
# does this in the task site_figures). It lists any figure it cannot find.
uv run python src/sync_site_figures.py

# Data dictionaries and inventory that register the datasets (see "ChartBook
# registration and data lineage"). Reads schemas only; skip it on a machine
# without _data/ (those pages then show "not built").
uv run python src/build_data_catalog.py
uv run chartbook docs build -f
```
If a file the report includes is missing from `_output/`, the report still
compiles and shows a "missing file" placeholder in its place; if a registered
dataframe or chart is missing, the site marks it "not built". Check for both
before submitting. (`chartbook` prints a warning that the folder "is not a
pipeline you trust". It is harmless: every page still renders.)

### 7. Where the results are

| What | Where |
|---|---|
| **Report** | `reports/report.pdf` (source `reports/report.tex`) |
| **Website** | `docs/index.html` (open in a browser); published at <https://saatvikraoiitgn.github.io/p13_kozak_nagel_santosh_2020/> |
| Tables for the report | `_output/*.tex` (also `.csv` or `.parquet` for the numbers) |
| Figures | `_output/*.png` (Figures 2 to 4 and the extension); interactive versions `_output/*.html` |
| Tour notebook | `_output/01_tour.html` |
| Test results | `_output/pytest_results.xml` (written by `doit run_pytest`) |
| Pulled and intermediate data | `_data/` (ignored by Git; can be deleted and rebuilt) |

Key output files by report section:

| Report section | Main files in `_output/` |
|---|---|
| Data validation | `validation_results`, `validation_sample_attrition`, `validation_eligible_stocks.png`, `anomaly50_validation` |
| Replication: Figure 2 | `fig2a_l2_model_selection`, `fig2b_sparsity` |
| Replication: Table 1, Figures 3 and 4 | `table_1a_replication`, `table_1b_replication`, `fig3_dual_penalty_oos_r2.png`, `fig4a_l2_model_selection.png`, `fig4b_sparsity.png`, `fig_oos_sharpe_l2.png`, `replication_figure_checks` |
| Replication: Tables 3 and 4 | `table_3a_replication`, `table_3b_replication`, `table_4_replication`, `table_4_wfr`, `table_4_interactions` |
| Update through 2025 | `update_table_4`, `update_table_1`, `update_table_3a`, `update_table_3b`, `update_shrinkage_path`, `update_fig*.png` |
| Extension | `extension_metrics`, `extension_kappa_path`, `extension_metrics_35`, `extension_robustness`, and the `*_summary.txt` files |

(Names without an extension exist as `.tex` and `.csv`/`.parquet`.)

### Computational requirements

- **Disk:** about 5 GB for `_data/` in the working copy used for submission
  (about 2 GB of it is the daily CRSP stock file, one parquet file per year,
  1960 to 2025), plus about 1 GB for `.venv/`. Allow 8 GB free.
- **Time and memory:** full reproduction (path A) is computationally intensive.
  The runtime depends on your hardware and on WRDS download speeds; the slowest
  steps are the WRDS pulls (above all the daily CRSP stock file, pulled one year
  at a time), the daily characteristic and interaction-portfolio construction,
  and the walk-forward extension (monthly re-estimation with cross-validation).
  Path B and the public-data subset are much lighter.
- **Randomness:** cross-validation uses contiguous folds (no random split), and
  the extension's block bootstrap uses a fixed seed (`BOOTSTRAP_SEED` in
  `src/evaluate_extension.py`), so reruns on the same data should agree. We
  have not compared two independent full runs.

### Data limitations

- WRDS data are revised over time. A fresh pull can differ slightly from the
  one used for the submitted results, so tiny differences are possible and are
  not errors.
- The authors do not post their interaction or financial-ratio portfolios, so
  Table 3 and rows 2 and 3 of Table 4 are independent partial replications on
  our own build. WRDS financial ratios start in 1970, whereas the paper's
  Panel B starts in 1968.
- CRSP's daily index (`crsp.dsi`) ends on 2024-12-31 (issue #39), so the
  market-return validation cannot cover 2025 and the beta-arbitrage anomaly
  cannot be computed after January 2025 (the extension names the months).
- Short interest is built from Compustat's legacy and current short-interest tables with a one-month lag; it is one of the anomalies that does not match the authors' posted portfolio closely (see Known gaps).
- See [Known gaps](#known-gaps) for the anomalies that do not match the
  authors' posted portfolios and for every result that misses its tolerance.

## Extension

*Agreed with the instructor; the extension is graded against this section.*

**Gap in the paper.** The paper's sample ends in 2017 and uses one
cross-validated kappa for the whole estimation window. It does not test whether
re-estimating the amount of shrinkage over time improves out-of-sample
performance when market conditions change, for example in the COVID-19 crash.

**What we build.** A walk-forward test comparing two ways of choosing kappa:

- *Fixed*: kappa chosen once by cross-validation on data through 2014-12-31,
  then held constant, as in the paper.
- *Rolling*: kappa re-chosen by cross-validation every month, using only the
  data available before that month (an expanding window).

The fixed arm holds **kappa** constant. As a robustness arm we instead hold the
penalty gamma = tau / (kappa^2 T) constant; the two differ when volatility
spikes, because gamma moves with tr(Sigma). All arms use the same data, the
same market betas (estimated on the training data only) and the same
out-of-sample days. Portfolios are scaled to market volatility using data
through 2014 only, so nothing from the evaluation period enters the estimates.

**Frozen design.** These values were fixed on 2026-12-06 (issue #55), before
any extension result, and are recorded in `src/extension_spec.py`:

| Item | Value |
|---|---|
| Fixed arm's training sample | through 2014-12-31 |
| Re-estimation | every month, expanding window |
| Main evaluation window | COVID-19, 2020-01 to 2021-12 |
| Comparison windows | 2015-2019 (pre-COVID) and 2022-2025 (post-COVID) |
| Metrics | out-of-sample cross-sectional R^2 and annualized Sharpe ratio |
| Win rule | rolling beats fixed in a window only if it is higher on **both** metrics; anything else is reported as "no clear improvement" |

A paired block bootstrap of the rolling-minus-fixed difference is reported
alongside, to show how much of a gap could be noise; it does not change the
verdict.

**Portfolio set (changed 2026-12-09, issue #61).** The design originally used
the 35 anomalies we had built at the time. Once all 50 were built, the group
switched the update and the extension to the full 50, which match the paper's
set. The reason is data availability; no 50-anomaly extension result had been
computed when the change was made. The earlier 35-anomaly run is reported in
the report as a sensitivity check.

**No look-ahead.** Each month's model uses only data dated before that month:
betas, covariance, means, the kappa grid and the cross-validation folds. Tests
check this by changing all later data and confirming that earlier estimates do
not move, and the engine raises an error if a training window ever reaches into
its evaluation month.

**Who would use it.** A quantitative researcher who wants a sanity check of the
shrinkage approach on recent data, or who wants to run walk-forward tests of
fixed versus updated shrinkage over market regimes of their own choosing. The
walk-forward engine (`src/walk_forward.py`) takes any returns table in the
project's format, so it can be pointed at a different set of portfolios.

**How we will know it worked.** We reproduce the paper's Tables 1, 3, and 4
and the shrinkage path; we compare the updated results with the paper's; and
we compare fixed versus rolling shrinkage on the same data and measures,
including during COVID-19.

### Data validation (agreed)

The checks agreed with the instructor, with their tolerances fixed in advance
in `src/validation_tolerances.py`. Each one is computed by code and reported in
the report's Data Validation section with a pass or fail:

| Check | Where it is computed | Tested in |
|---|---|---|
| Market return from CRSP stock data versus CRSP's published value-weighted return (`crsp.dsi`, monthly) | `src/calc_data_validation.py` | `test_calc_data_validation.py` |
| No missing trading days, especially in March 2020 | `src/calc_data_validation.py` | `test_calc_data_validation.py` |
| Long-short portfolio weights net to zero | `src/calc_data_validation.py` (`check_net_zero_weights`): implemented and unit-tested, **not yet run on the real portfolio weights** | `test_calc_data_validation.py` |
| The 0.01% market-cap filter, with the share of stocks it removes each month | `src/calc_data_validation.py` | `test_calc_data_validation.py` |
| Our 50 anomaly portfolios versus the authors' posted portfolios (correlation per anomaly) | `src/validate_anomaly50.py` | `test_compare_with_posted.py` |
| Deliverables: observations remaining after each filter (table), eligible stocks over time (figure) | `src/calc_data_validation.py` | `test_calc_data_validation.py` |

The unit tests check that each validation computes what it should on small
hand-built cases. Every check except the net-zero-weights check also runs on
the real data in the pipeline (`doit`, tasks `data_validation` and
`validate_anomaly50`), because they need WRDS data. Not yet implemented: a
gross-exposure check on the weights, and the tracking error (not only the
correlation) against the authors' portfolios (issue #12). The CRSP index (`crsp.dsi`) ends on
2024-12-31 (issue #39), so the market-return check cannot cover 2025; the
trading-day check uses the NYSE calendar for dates after that.

### Known gaps

Reported, not tuned away. The report lists each of these in its table captions
and in the "What did not" paragraph of its conclusion, which names the failed cells.

- **Data validation.** The market-return check (our CRSP-based market return
  versus CRSP's published value-weighted return) fails its pre-set tolerance (largest monthly
  difference 0.0080 against a limit of 0.001, in October 1974); the correlation
  (0.9995) passes. The other three checks pass.
- **Rebuilt anomalies.** Eleven of the 50 rebuilt portfolios have a daily
  correlation below 0.90 with the authors' posted portfolios (the average over
  all 50 is about 0.87). The worst cases are `noa`, `gltnoa`, `indmomrev`,
  `sue` and `nissm`, whose documented definition gives the opposite sign to the
  posted portfolio. The causes, where known, are in `OWN_BUILD.md`.
- **Replication cells that miss their pre-set tolerance.** Table 4, first row,
  FF 6-factor cell; Table 4, interaction row, FF 6-factor cell; the order (not
  the set) of the first four principal components selected in Figure 4; and the
  top-factor overlap for Table 3(a) (3 of 11 against a requirement of 6).
  Table 3(b) meets its overlap tolerance.
- **Update.** The shrinkage-path summary says the paper's finding that a few
  PCs, not a few characteristics, carry the SDF does not clearly hold on the
  longer sample, and the Table 3 principal components that carry the SDF change
  with the longer sample. See the report's Update section.
- **Partial replications.** The interaction and WRDS financial-ratio results
  (Table 3 and Table 4 rows 2 and 3) are independent partial replications: the
  authors do not post those portfolios, and the ratio data start in 1970.
- **Coverage.** CRSP's daily equal-weighted index ends in 2024, so the
  beta-arbitrage anomaly cannot be computed after January 2025; the extension's
  outputs name any portfolio without coverage, month by month.

### Other commands

#### Unit Tests and Doc Tests

See [section 5](#5-tests) for the commands. Tests marked `reference_data` check the replication against the authors'
posted portfolios. They skip if `_data/kozak` is empty; run `uv run doit pull:kozak`
(no credentials needed) to enable them. CI downloads these files and sets
`REQUIRE_REFERENCE_DATA=1`, which turns a missing file into a test failure
instead of a skip. Tests that need WRDS data are always skipped in CI.

#### ChartBook site

`uv run doit build_chartbook_site` first builds every dataframe, chart and
notebook registered in `chartbook.toml` (so it can trigger WRDS-based tasks),
then the site, into `docs/`. To rebuild only the site from existing outputs,
use `uv run chartbook docs build -f` (see
[section 6](#6-rebuild-the-report-and-website-from-existing-outputs-path-b)).
Open `docs/index.html` to view it. The site's guide to the results is the
"Results Guide" page (source `docs_src/site/results_guide.md`); the figures it
shows are copied from `_output/` by the task `site_figures` and are not
committed.

On a fresh clone ChartBook prints a warning that the folder "is not a pipeline
you trust". It is harmless here: an untrusted build renders every page, and
trusting the folder (`chartbook trust`) only adds a link to your local copy of
the site, so no `chartbook trust` step is needed.

#### ChartBook registration and data lineage

`chartbook.toml` registers three kinds of dataframes. Keys sort in this order in
the site's navigation:

| Keys | What | Where it comes from |
|---|---|---|
| `s0_raw_*`, `s0_clean_*`, `s0_portfolio_*`, `s0_data_inventory` | Every raw pull, cleaned characteristic set and own-build portfolio table in `_data/`, plus an inventory (rows, columns, date range, size) | `_output/catalog_*.parquet`, `data_inventory.parquet`, written by the task `data_catalog` |
| `s1_*` to `s5_*` | The result tables: validation, replication, update, extension, robustness | the tasks named on each page |
| charts, notebook | Figure 2 and the extension chart; the tour | `_output/*.html`, `01_tour.ipynb` |

Each page states its source tables, the doit task and script that write it, the
datasets it is built from and its access type. The **Data Lineage** page of the
site (`docs_src/site/data_lineage.md`) has the full map from raw pulls to
exhibits. The lineage lives in one place, `src/data_lineage.py`; the block of
registrations in `chartbook.toml` between the `GENERATED` markers and the lineage
page are generated from it with

```bash
uv run python src/build_data_catalog.py --write-docs
```

and `uv run pytest src/test_data_lineage.py` fails if they are out of date or if
a declared upstream dataset does not match what the task in `dodo.py` reads and
writes.

**Licensed data is not published.** ChartBook shows the first rows of every
registered file, so CRSP, Compustat, Wharton Financial Ratios and the WRDS copy of
the Fama-French library, and the own-build portfolios derived from them, are
registered through *data dictionaries* (column names and types, no values), never
through the data files. `enable_data_download` is off, `docs/` is ignored by Git
and no file of `_data/` is copied into the site. The tests check that no
registration points into `_data/` and that the dictionaries hold only
`position`, `column` and `type`. The result tables registered on the site hold
aggregate statistics (coefficients, alphas, correlations), not WRDS records.

#### Publishing the site (GitHub Pages)

The published site is built locally and pushed to the `gh-pages` branch, which
GitHub Pages serves. It is not built in CI because most of it (the update, the
extension, the own-build portfolios and the data validation) needs WRDS data.
After the full pipeline has run, publish with:
```bash
uv run doit publish_site
```
This rebuilds the site, then commits `docs/` to `gh-pages` with a
`source_commit.txt` recording the commit of `main` it was built from. Run it
from a clean, up-to-date `main`. Plain `doit` never publishes.

When `main` moves past the published commit, the "Site freshness reminder"
workflow opens an issue titled "Site is out of date: run doit publish_site",
and closes it once the site is published again.


#### Setting Environment Variables

You can [export your environment variables](https://stackoverflow.com/questions/43267413/how-to-set-environment-variables-from-env-file)
from your `.env` files like so, if you wish. This can be done easily in a Linux or Mac terminal with the following command:
```bash
set -a  # automatically export all variables
source .env
set +a
```
On Windows (PowerShell):
```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') } }
```

### Formatting

This project uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting Python code.

```bash
# Auto-fix linting issues (e.g., unused imports, undefined names)
ruff check . --fix

# Format code (consistent style, spacing, line length)
ruff format .

# Sort imports, then fix linting issues, then format
ruff format . && ruff check --select I --fix . && ruff check --fix .
```

- `ruff check --fix` applies safe auto-fixes for linting violations
- `ruff format` formats code similar to Black
- `--select I` targets only import sorting rules (isort-compatible)

### General Directory Structure

 - The `assets` folder is used for things like hand-drawn figures or other
   pictures that were not generated from code. These things cannot be easily
   recreated if they are deleted.

 - The `_output` folder, on the other hand, contains dataframes and figures that are
   generated from code. The entire folder should be able to be deleted, because
   the code can be run again, which would again generate all of the contents.

 - The `data_manual` is for data that cannot be easily recreated. This data
   should be version controlled. Anything in the `_data` folder or in
   the `_output` folder should be able to be recreated by running the code
   and can safely be deleted.

 - I'm using the `doit` Python module as a task runner. It works like `make` and
   the associated `Makefile`s. To rerun the code, run
   `uv run doit` from the project root (not from `src`). Note that doit is very flexible and can be used to run code
   commands from the command prompt, thus making it suitable for projects that
   use scripts written in multiple different programming languages.

 - I'm using the `.env` file as a container for absolute paths that are private
   to each collaborator in the project. You can also use it for private
   credentials, if needed. It should not be tracked in Git.

### Data and Output Storage

I'll often use a separate folder for storing data. Any data in the data folder
can be deleted and recreated by rerunning the PyDoit command (the pulls are in
the dodo.py file). Any data that cannot be automatically recreated should be
stored in the "data_manual" folder. Because of the risk of manually-created data
getting changed or lost, I prefer to keep it under version control if I can.
Thus, data in the "_data" folder is excluded from Git (see the .gitignore file),
while the "data_manual" folder is tracked by Git.

Output is stored in the "_output" directory. This includes dataframes, charts, and
rendered notebooks. When the output is small enough, I'll keep this under
version control. I like this because I can keep track of how dataframes change as my
analysis progresses, for example.

Of course, the _data directory and _output directory can be kept elsewhere on the
machine. To make this easy, I always include the ability to customize these
locations by defining the path to these directories in environment variables,
which I intend to be defined in the `.env` file, though they can also simply be
defined on the command line or elsewhere. The `settings.py` is responsible for
loading these environment variables and doing some preprocessing on them.
The `settings.py` file is the entry point for all other scripts to these
definitions. That is, all code that references these variables and others are
loaded by importing `config`.

### Naming Conventions

 - **`pull_` vs `load_`**: Files or functions that pull data from an external
 data source are prepended with "pull_", as in "pull_fred.py". Functions that
 load data that has been cached in the "_data" folder are prepended with "load_".
 For example, inside of the `pull_CRSP_Compustat.py` file there is both a
 `pull_compustat` function and a `load_compustat` function. The first pulls from
 the web, whereas the other loads cached data from the "_data" directory.


### Dependencies and Virtual Environments

#### Working with uv

`pyproject.toml` lists the packages the project uses directly, and `uv.lock`
pins every package, including indirect dependencies, so a clean clone installs
exactly the environment the pipeline was tested with. These two files are the
source of truth; CI runs `uv sync --locked`, which fails if the lock is out of
date.

To add or upgrade a package:
```bash
uv add "package==1.2.3"   # updates pyproject.toml and uv.lock
uv run pytest
```
Then regenerate `requirements.txt`, which is kept only for people who prefer
`pip install -r requirements.txt`:
```bash
uv export --format requirements.txt --no-hashes --no-emit-project -o requirements.txt
```
Note that `wrds` requires `pandas<2.3`, so pandas stays on 2.2.x.
