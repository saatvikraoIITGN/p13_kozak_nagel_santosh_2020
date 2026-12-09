"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import sys

sys.path.insert(1, "./src/")

import shutil
from os import environ
from pathlib import Path

from settings import config
from pull_kozak_data import KOZAK_OUTPUT_FILES
from returns_table import returns_table_path
from wrds_outputs import (
    COMPUSTAT_ANNUAL_ANOMALY_FILE,
    COMPUSTAT_QUARTERLY_ANOMALY_FILE,
    FF5_DAILY_FILE,
    FF_DAILY_FILE,
    CRSP_COMPUSTAT_OUTPUT_FILES,
    CRSP_DAILY_MANIFEST_FILE,
    CRSP_DSI_FILE,
    CRSP_LISTING_FILE,
    CRSP_MONTHLY_SHARES_FILE,
    FF49_SIC_FILE,
    KOZAK_DIR_NAME,
)

DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}


BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")

## Helpers for handling Jupyter Notebook tasks
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"
def jupyter_to_md(notebook_path, output_dir=OUTPUT_DIR):
    """Requires jupytext"""
    return f"jupytext --to markdown --output-dir={output_dir} {notebook_path}"
def jupyter_clear_output(notebook_path):
    """Clear the output of a notebook"""
    return f"jupyter nbconvert --ClearOutputPreprocessor.enabled=True --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
# fmt: on


def mv(from_path, to_path):
    """Move a file to a folder"""
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {from_path} {to_path}"
    else:
        command = f"move {from_path} {to_path}"
    return command


def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file


##################################
## Begin rest of PyDoit tasks here
##################################


def task_config():
    """Create empty directories for data and output if they don't exist"""
    return {
        "actions": ["python ./src/settings.py"],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "file_dep": ["./src/settings.py"],
        "clean": [],
    }


def task_pull():
    """Pull data from external sources"""
    yield {
        "name": "crsp_stock",
        "doc": "Pull CRSP stock data from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_stock.py",
        ],
        "targets": [DATA_DIR / "CRSP_monthly_stock.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_stock.py"],
        "clean": [],
    }
    yield {
        "name": "crsp_compustat",
        "doc": "Pull CRSP Compustat data from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_Compustat.py",
        ],
        "targets": [DATA_DIR / name for name in CRSP_COMPUSTAT_OUTPUT_FILES],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_Compustat.py"],
        "clean": [],
    }
    yield {
        "name": "crsp_daily",
        "doc": "Pull CRSP daily stock file (one parquet per year) and daily index from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_daily.py",
        ],
        "targets": [
            DATA_DIR / CRSP_DAILY_MANIFEST_FILE,
            DATA_DIR / CRSP_DSI_FILE,
        ],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_daily.py"],
        "clean": [],
    }
    yield {
        "name": "kozak",
        "doc": "Download the authors' posted portfolios and Fama-French files (no WRDS needed)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_kozak_data.py",
        ],
        "targets": [DATA_DIR / KOZAK_DIR_NAME / name for name in KOZAK_OUTPUT_FILES],
        "file_dep": ["./src/settings.py", "./src/pull_kozak_data.py"],
        "clean": [],
    }

    yield {
        "name": "compustat_anomalies",
        "doc": "Pull the extra Compustat annual and quarterly variables the 50 anomalies need",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_compustat_anomalies.py",
        ],
        "targets": [
            DATA_DIR / COMPUSTAT_ANNUAL_ANOMALY_FILE,
            DATA_DIR / COMPUSTAT_QUARTERLY_ANOMALY_FILE,
        ],
        "file_dep": ["./src/settings.py", "./src/pull_compustat_anomalies.py"],
        "clean": [],
    }
    yield {
        "name": "crsp_listing",
        "doc": "Pull CRSP listing dates and split-adjusted monthly shares (age, share issuance)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_listing.py",
        ],
        "targets": [DATA_DIR / CRSP_LISTING_FILE, DATA_DIR / CRSP_MONTHLY_SHARES_FILE],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_listing.py"],
        "clean": [],
    }
    yield {
        "name": "ff49",
        "doc": "Download Ken French's 49-industry SIC mapping (no WRDS needed)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_ff_industries.py",
        ],
        "targets": [DATA_DIR / FF49_SIC_FILE],
        "file_dep": ["./src/settings.py", "./src/pull_ff_industries.py"],
        "clean": [],
    }


## Notebooks registered here are executed and exported to OUTPUT_DIR.
## Format: "name.ipynb.py": {"path": ..., "file_dep": [...], "targets": [...]}
notebook_tasks = {
    "01_tour.ipynb.py": {
        "path": "./src/01_tour.ipynb.py",
        "file_dep": [
            "./src/table_1a.py",
            "./src/scs_estimator.py",
            DATA_DIR / KOZAK_DIR_NAME / "managed_portfolios_anom_d_50.csv",
        ],
        "targets": [],
    },
}


# fmt: off
def task_run_notebooks():
    """Preps the notebooks for presentation format.
    Execute notebooks if the script version of it has been changed.
    """
    for notebook in notebook_tasks.keys():
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix("")  # strips .py, leaves .ipynb
        notebook_name = notebook_path.stem  # e.g. "01_example_notebook_interactive"
        yield {
            "name": notebook,
            "actions": [
                """python -c "import sys; from datetime import datetime; print(f'Start """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                mv(notebook_path, OUTPUT_DIR),
                """python -c "import sys; from datetime import datetime; print(f'End """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "task_dep": ["pull:kozak"],
            "targets": [
                OUTPUT_DIR / f"{notebook_name}.html",
                OUTPUT_DIR / f"{notebook_name}.ipynb",
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
        }
# fmt: on

sphinx_targets = [
    "./docs/index.html",
]


def chartbook_output_files(manifest="./chartbook.toml"):
    """Files in OUTPUT_DIR that chartbook.toml registers (dataframes, charts, notebooks).

    The site task depends on all of them, so `doit` always builds every
    registered output before the site; otherwise the site can be built first
    and show an entry as "not built".
    """
    import tomllib

    with open(manifest, "rb") as handle:
        entries = tomllib.load(handle)
    files = []
    for section in ("dataframes", "charts", "notebooks"):
        for entry in entries.get(section, {}).values():
            path = Path(entry.get("path", ""))
            if path.parts[:1] == ("_output",):
                files.append(OUTPUT_DIR / path.name)
    return files


def task_build_chartbook_site():
    """Compile Sphinx Docs"""
    notebook_scripts = [
        Path(notebook_tasks[notebook]["path"])
        for notebook in notebook_tasks.keys()
    ]
    file_dep = [
        "./README.md",
        "./chartbook.toml",
        *notebook_scripts,
        *chartbook_output_files(),
    ]

    return {
        "actions": [
            "chartbook docs build -f",
        ],  # Use docs as build destination
        "targets": sphinx_targets,
        "file_dep": file_dep,
        "task_dep": [
            "run_notebooks",
        ],
        "clean": True,
    }


def task_publish_site():
    """Publish the built ChartBook site to the gh-pages branch (GitHub Pages)"""
    return {
        "actions": ["python ./src/publish_site.py"],
        "task_dep": ["build_chartbook_site"],
        "uptodate": [False],  # publishing is an explicit action: always run when asked
        "verbosity": 2,
    }


def task_paper_tables():
    """Typeset the paper's published values as LaTeX tables for the report"""
    names = [
        "paper_table_1a.tex",
        "paper_table_1b.tex",
        "paper_table_3a.tex",
        "paper_table_3b.tex",
        "paper_table_4.tex",
    ]
    return {
        "actions": ["python ./src/make_paper_tables.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": ["./src/make_paper_tables.py", "./src/paper_values.py"],
        "clean": True,
    }


def task_replication_table_4():
    """Replicate the first row of Table 4 (out-of-sample alpha) on the authors' portfolios"""
    kozak = DATA_DIR / KOZAK_DIR_NAME
    return {
        "actions": ["python ./src/table_4.py"],
        "targets": [OUTPUT_DIR / "table_4_replication.csv", OUTPUT_DIR / "table_4_replication.tex"],
        "file_dep": [
            "./src/table_4.py",
            "./src/scs_estimator.py",
            "./src/replication_tolerances.py",
            "./src/paper_values.py",
            # the authors' posted portfolios and the Fama-French files, from `doit pull:kozak`
            kozak / "managed_portfolios_anom_d_50.csv",
            kozak / "F-F_Research_Data_5_Factors_2x3_daily.csv",
            kozak / "F-F_Momentum_Factor_daily.csv",
        ],
        "task_dep": ["pull:kozak"],
        "clean": True,
    }


def task_pull_ff_daily():
    """Pull the daily Fama-French factors (and five factors plus momentum) from WRDS"""
    return {
        "actions": ["python ./src/settings.py", "python ./src/pull_ff_daily.py"],
        "targets": [DATA_DIR / FF_DAILY_FILE, DATA_DIR / FF5_DAILY_FILE],
        "file_dep": ["./src/settings.py", "./src/pull_ff_daily.py"],
        "clean": [],
    }


def task_own_build_returns_table():
    """Build the own-build anomaly portfolios from CRSP and Compustat as a validated returns table (about 15 minutes)"""
    return {
        "actions": ["python ./src/own_build.py"],
        "targets": [returns_table_path("anom50", "own", "daily", data_dir=DATA_DIR)],
        "file_dep": [
            "./src/own_build.py",
            "./src/build_portfolios.py",
            "./src/calc_monthly_panel.py",
            "./src/calc_price_characteristics.py",
            "./src/calc_compustat_panel.py",
            "./src/calc_compustat_characteristics.py",
            "./src/assemble_own_returns_table.py",
            "./src/returns_table.py",
            # raw inputs, each produced by a `pull` task
            DATA_DIR / "CRSP_daily_manifest.json",
            DATA_DIR / "Compustat_annual_anomalies.parquet",
            DATA_DIR / "CRSP_Comp_Link_Table.parquet",
            DATA_DIR / FF_DAILY_FILE,
        ],
        "clean": True,
    }


def task_update_through_2025():
    """Update: re-estimate Tables 1 and 4 on the own-build portfolios through 2025"""
    names = [
        "update_table_4.csv", "update_table_4.tex", "update_table_1.tex",
        "update_table_1_summary.csv", "update_table_1_top_factors.csv", "update_summary.txt",
    ]
    return {
        "actions": ["python ./src/update_through_2025.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": [
            "./src/update_through_2025.py",
            "./src/table_4.py",
            "./src/scs_estimator.py",
            returns_table_path("anom50", "own", "daily", data_dir=DATA_DIR),
            DATA_DIR / FF5_DAILY_FILE,
        ],
        "clean": True,
    }


def task_replication_table_1a():
    """Replicate Table 1(a) on the authors' portfolios and write it for the report"""
    return {
        "actions": ["python ./src/report_table_1a.py"],
        "targets": [
            OUTPUT_DIR / "table_1a_replication.tex",
            OUTPUT_DIR / "table_1a_replication.parquet",
        ],
        "file_dep": [
            "./src/report_table_1a.py",
            "./src/table_1a.py",
            "./src/scs_estimator.py",
            "./src/paper_values.py",
            "./src/replication_tolerances.py",
            DATA_DIR / KOZAK_DIR_NAME / "managed_portfolios_anom_d_50.csv",
        ],
        "task_dep": ["pull:kozak"],
        "clean": True,
    }


###############################################################
## LaTeX report
###############################################################


def task_compile_latex_docs():
    """Compile the project report to PDF."""
    file_dep = [
        "./reports/report.tex",
        "./reports/bibliography.bib",
        "./reports/my_article_header.sty",
        "./reports/my_common_header.sty",
        *[
            OUTPUT_DIR / f"paper_table_{t}.tex"
            for t in ("1a", "1b", "3a", "3b", "4")
        ],
        OUTPUT_DIR / "table_1a_replication.tex",
        # Add generated tables/figures from OUTPUT_DIR here so doit builds
        # them before the report. The report typesets a placeholder for any
        # missing input instead of failing.
    ]
    targets = ["./reports/report.pdf"]

    return {
        "task_dep": ["paper_tables", "replication_table_1a"],
        "actions": [
            "latexmk -xelatex -interaction=nonstopmode -halt-on-error -cd ./reports/report.tex",
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report.tex",
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


def task_run_pytest():
    """Run pytest and save results to OUTPUT_DIR"""
    src_py_files = list(Path("./src").glob("*.py"))
    test_output = OUTPUT_DIR / "pytest_results.xml"

    def run_pytest():
        import subprocess

        result = subprocess.run(
            ["pytest", f"--junitxml={test_output}"],
        )
        if result.returncode != 0:
            # Remove the XML so doit won't consider the target up-to-date
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"pytest failed with exit code {result.returncode}")

    return {
        "actions": [run_pytest],
        "targets": [test_output],
        "file_dep": src_py_files,
        "clean": True,
        "verbosity": 2,
    }


# `doit` with no arguments runs every task except publish_site, which pushes to
# GitHub and must only run when asked for by name (`doit publish_site`).
DOIT_CONFIG["default_tasks"] = [
    name[len("task_") :]
    for name, value in list(globals().items())
    if name.startswith("task_") and callable(value) and name != "task_publish_site"
]
