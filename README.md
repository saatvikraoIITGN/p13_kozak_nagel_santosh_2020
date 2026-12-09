P13 Shrinking the Cross-Section
===============================

## About this project

Replication, update, and extension of Kozak, Nagel, and Santosh (2020),
"Shrinking the cross-section," *Journal of Financial Economics* 135(2),
271-292 (FINM 32800 final project, group P13).

The paper builds a stochastic discount factor (SDF) from many anomaly
portfolios using a prior that expected returns load on high-variance
principal components. This is a ridge (L2) penalty, optionally with an L1
penalty for sparsity, and the shrinkage level kappa is chosen by
cross-validation. We port the authors' MATLAB estimator to tested Python and
show that it reproduces the published numbers.

What the pipeline produces:

1. **Anomaly portfolios** built from CRSP and Compustat (WRDS), validated
   against independent sources.
2. **Replication** of Table 1, Table 3, the cross-validated shrinkage path, and
   Table 4. Tolerances are fixed in advance in `src/replication_tolerances.py`
   and compared against `src/paper_values.py`.
3. **Update**: re-estimation through the most recent data on WRDS.
4. **Extension**: fixed versus rolling shrinkage (see below).
5. A LaTeX report (`reports/report.tex`) and a ChartBook site.

## Extension

*Agreed with the instructor; the extension is graded against this section.*

**Gap in the paper.** The paper's sample ends in 2017 and uses one
cross-validated kappa for the whole estimation window. It does not test whether
re-estimating the amount of shrinkage over time improves out-of-sample
performance when market conditions change, for example in the COVID-19 crash.

**What we build.** A walk-forward test comparing two ways of choosing kappa:

- *Fixed*: kappa estimated once on historical data, as in the paper.
- *Rolling*: kappa periodically re-estimated as new data arrive.

The fixed arm holds **kappa** constant. As a robustness arm we instead hold
gamma = tau / (kappa^2 T) constant; the two differ when volatility spikes
because gamma moves with tr(Sigma). Both models use only information available
before each evaluation day (no look-ahead; tested in `src/test_walk_forward.py`).

**Frozen design** (recorded in `src/extension_spec.py` before any extension
result was computed; confirmed 2026-12-06, issue #55):

- *Portfolios:* the 50 own-built anomaly portfolios, because the authors' posted
  data end in 2017. The design was first set on the 35 anomalies built at the
  time; on 2026-12-09, once all 50 existed, issue #61 switched to the full 50
  (the paper's set) before any result on the 50 was computed. The earlier
  35-anomaly run is reported as a sensitivity check, not hidden.
- *Fixed arm:* kappa chosen once by cross-validation on data through
  2014-12-31.
- *Rolling arm:* kappa re-chosen by cross-validation every month on an
  expanding window of data available before that month.
- *Evaluation windows:* COVID-19 2020-01 to 2021-12 (main), with 2015-2019 and
  2022-2025 as comparisons.
- *Metrics:* out-of-sample cross-sectional R^2 and out-of-sample Sharpe ratio.
- *Win rule:* rolling beats fixed in a window only if it is higher on **both**
  metrics; any other outcome is reported as "no clear improvement".

**Who would use it.** A quantitative researcher who wants a sanity check of the
shrinkage approach on recent data, or who wants to run walk-forward tests of
fixed versus updated shrinkage over market regimes of their own choosing.

**How we will know it worked.** We reproduce the paper's Tables 1, 3, and 4
and the shrinkage path; we compare the updated results with the paper's; and
we compare fixed versus rolling shrinkage on the same data and evaluation
measures, including during COVID-19.

### Data validation (agreed)

Each check runs as an automated pipeline test with tolerances fixed in advance
(`src/validation_tolerances.py`):

- Market return computed from CRSP stock data versus the published CRSP
  value-weighted market return. The WRDS index
  table (`crsp.dsi`) ends 2024-12-31 (issue #39), so this check cannot cover
  2025; data after that date are checked by the other tests only.
- No missing trading days, especially during the March 2020 crash.
- Long-short anomaly portfolio weights have the intended net exposure of zero.
- The paper's market-cap filter (excludes stocks below 0.01% of total market
  capitalization) is applied and the number of stocks removed each month is
  tracked.
- Our anomaly portfolio returns versus the authors' posted portfolios
  (correlation per anomaly).
- Deliverables: a table of observations remaining after each filter, and a
  figure of the number of eligible stocks over time.

## Quick Start

The quickest way to run code in this repo is to use the following steps.

You must have TeX Live (or another LaTeX distribution providing `latexmk` and
`xelatex`) installed and on your path to build the report. Installers:
[Windows](https://tug.org/texlive/windows.html#install),
[macOS](https://tug.org/mactex/mactex-download.html).

The project uses **Python 3.12** and [uv](https://docs.astral.sh/uv/) for
dependency management. Install uv
([instructions](https://docs.astral.sh/uv/getting-started/installation/)), then
create the environment from the lock file:
```bash
uv sync --locked
```
This installs Python 3.12 if needed (the version is in `.python-version`) and
the exact package versions in `uv.lock` into `.venv`. Run every command through
`uv run` (for example `uv run doit`), or activate the environment with
`source .venv/bin/activate` (Windows: `.venv\Scripts\activate`).

The full data pipeline pulls CRSP and Compustat data from WRDS. Each person
running those pulls needs their own WRDS account and access; do not share or
commit passwords, tokens, or other credentials. Copy `.env.example` to `.env`
and replace the example `WRDS_USERNAME` with your own username. The WRDS
connection may prompt for your password if you have not configured local
credentials. `.env` is ignored by Git. A clean clone can run the non-WRDS tests
without credentials, but running the WRDS data-pull tasks requires WRDS access.

To estimate Table 1(a) on the authors' daily anomaly portfolios, first download
the authors' posted files (including
[`managed_portfolios_anom_d_50.csv`](https://raw.githubusercontent.com/serhiykozak/SCS/master/Data/Instruments/managed_portfolios_anom_d_50.csv))
into the ignored `_data/kozak` directory, then run:
```bash
uv run doit pull:kozak
uv run python src/table_1a.py
```
The script reports the selected shrinkage parameter, the top factors, and a
comparison with the published Table 1(a) values using the fixed `REFERENCE`
tolerances. The estimator follows the authors' public SCS MATLAB
[L2](https://github.com/serhiykozak/SCS/blob/master/SCS_L2est.m) and
[cross-validation](https://github.com/serhiykozak/SCS/blob/master/cross_validate.m)
implementation; this benchmark run does not replace the project's independent
CRSP/Compustat portfolio build.

Data pull tasks (`doit pull`): `crsp_stock` and `crsp_compustat` (monthly CRSP,
Compustat, link table, Fama-French) and `crsp_daily` (daily CRSP stock file, one
parquet per year, plus the daily market index) need WRDS. The `kozak` task
downloads the authors' posted portfolios and Fama-French files from
github.com/serhiykozak/SCS and needs no credentials. Everything lands in the
gitignored `_data` folder.

To reproduce the FF25 warm-up without WRDS, run `doit ff25_warmup` from the
repository root. It downloads the authors' reference data and writes Figure 2a,
Figure 2b, and their Parquet data to `OUTPUT_DIR` (`_output` by default).
The PNGs are used by the report and the HTML versions by ChartBook.
Run `pytest src/test_ff25_warmup.py` after the download to check the figures
against the paper using the project's reference tolerances.

Finally, run the project tasks:
```bash
uv run doit
```
And that's it!


### Other commands

#### Unit Tests and Doc Tests

You can run the unit test, including doctests, with the following command:
```
uv run pytest --doctest-modules
```

Tests marked `reference_data` check the replication against the authors'
posted portfolios. They skip if `_data/kozak` is empty; run `uv run doit pull:kozak`
(no credentials needed) to enable them. CI downloads these files and sets
`REQUIRE_REFERENCE_DATA=1`, which turns a missing file into a test failure
instead of a skip. Tests that need WRDS data are always skipped in CI.

#### ChartBook site

Build the ChartBook site (into `docs/`) with:
```bash
uv run doit build_chartbook_site
```
This first builds every dataframe, chart and notebook registered in
`chartbook.toml`, then the site, and needs no WRDS access for the parts built
from the authors' public data. Open `docs/index.html` to view it.

On a fresh clone ChartBook prints a warning that the folder "is not a pipeline
you trust". It is harmless here: an untrusted build renders every page, and
trusting the folder (`chartbook trust`) only adds a link to your local copy of
the site, so no `chartbook trust` step is needed.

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
   the associated `Makefile`s. To rerun the code, install `doit`
   (https://pydoit.org/) and execute the command `doit` from the `src`
   directory. Note that doit is very flexible and can be used to run code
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
