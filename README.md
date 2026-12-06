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
because gamma moves with tr(Sigma). The comparison uses the 50 anomaly
portfolios. We compare out-of-sample performance with the COVID-19 period
(2020-2021) as the main regime and other market periods as comparisons. Both
models use only information available before the evaluation period (no
look-ahead). Details to be fixed before results are computed (and recorded in
`src/extension_spec.py`): the fixed baseline sample, the re-estimation
frequency and window type, the exact evaluation windows, the metrics, and the
rule for declaring one approach better.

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
  value-weighted market return.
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

First, create a virtual environment and activate it:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```
Then install the dependencies:
```bash
pip install -r requirements.txt
```

Finally, run the project tasks:
```bash
doit
```
And that's it!


### Other commands

#### Unit Tests and Doc Tests

You can run the unit test, including doctests, with the following command:
```
pytest --doctest-modules
```

You can build the documentation with:
```
rm ./src/.pytest_cache/README.md
jupyter-book build -W ./
```
Use `del` instead of rm on Windows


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

#### Working with `pip` requirements

This project uses `pip` with a virtual environment. Install requirements with:
```bash
pip install -r requirements.txt
```

To update the requirements file after adding new packages:
```bash
pip freeze > requirements.txt
```

