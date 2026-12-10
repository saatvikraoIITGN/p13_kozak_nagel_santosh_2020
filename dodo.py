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

from clean_ff25 import FF25_FACTORS, FF25_PORTFOLIOS
from ff25_warmup import FIGURE_FORMATS, FIGURE_NAMES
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

def q(path):
    """Quote a path for a shell command, so a folder with spaces (common on
    Windows, e.g. C:\\Users\\Jane Doe\\...) stays one argument. Double quotes
    work in both cmd.exe and POSIX shells."""
    return f'"{path}"'


# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {q(notebook_path)}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={q(output_dir)} {q(notebook_path)}"
def jupyter_to_md(notebook_path, output_dir=OUTPUT_DIR):
    """Requires jupytext"""
    return f"jupytext --to markdown --output-dir={q(output_dir)} {q(notebook_path)}"
def jupyter_clear_output(notebook_path):
    """Clear the output of a notebook"""
    return f"jupyter nbconvert --ClearOutputPreprocessor.enabled=True --ClearMetadataPreprocessor.enabled=True --inplace {q(notebook_path)}"
# fmt: on


def mv(from_path, to_path):
    """Move a file to a folder"""
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {q(from_path)} {q(to_path)}"
    else:
        command = f"move /Y {q(from_path)} {q(to_path)}"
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
        "doc": "Pull CRSP listing dates and monthly shares (age, share issuance)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_crsp_supplemental.py",
        ],
        "targets": [DATA_DIR / CRSP_LISTING_FILE, DATA_DIR / CRSP_MONTHLY_SHARES_FILE],
        "file_dep": ["./src/settings.py", "./src/pull_crsp_supplemental.py"],
        "clean": [],
    }


def task_pull_optional():
    """Optional pulls (not run by plain `doit`): CRSP monthly stock file and index, Ken French's 49-industry SIC ranges.

    No other task or module reads their outputs: the anomaly characteristics use the
    daily CRSP files (pull:crsp_daily) and the industry mapping from pull_industry_mapping
    (Siccodes49.zip). Run them by name: `doit pull_optional` or `doit pull_optional:crsp_stock`.
    """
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
                f"jupytext --to notebook --output {q(notebook_path)} {q(pyfile_path)}",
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


def task_ff25_warmup():
    """Generate Figure 2 and its numerical results using public reference data."""
    return {
        "actions": ["python ./src/ff25_warmup.py"],
        "file_dep": [
            DATA_DIR / KOZAK_DIR_NAME / FF25_PORTFOLIOS,
            DATA_DIR / KOZAK_DIR_NAME / FF25_FACTORS,
            "./src/clean_ff25.py",
            "./src/ff25_warmup.py",
            "./src/scs_estimator.py",
            "./src/settings.py",
        ],
        "targets": [
            OUTPUT_DIR / f"{name}.{extension}"
            for name in FIGURE_NAMES
            for extension in FIGURE_FORMATS
        ],
        "clean": True,
    }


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


def task_site_figures():
    """Copy the figures the website's Results Guide shows from _output into docs_src/site/figures"""
    from sync_site_figures import SITE_FIGURES, SITE_FIGURES_DIR

    return {
        "actions": ["python ./src/sync_site_figures.py"],
        "file_dep": [
            "./src/sync_site_figures.py",
            *[OUTPUT_DIR / name for name in SITE_FIGURES],
        ],
        "targets": [SITE_FIGURES_DIR / name for name in SITE_FIGURES],
        "clean": True,
    }


def task_data_catalog():
    """Write the metadata-only data dictionaries and inventory that register the datasets in ChartBook"""
    import data_lineage

    producers = sorted({d.task for d in data_lineage.DATASETS})
    return {
        "actions": ["python ./src/build_data_catalog.py"],
        "file_dep": ["./src/build_data_catalog.py", "./src/data_lineage.py"],
        # reads schemas and one date column of the files these tasks write
        "task_dep": producers,
        "targets": [
            OUTPUT_DIR / "data_inventory.parquet",
            OUTPUT_DIR / "data_inventory.csv",
            *[OUTPUT_DIR / d.catalog_name for d in data_lineage.DATASETS if d.registered],
        ],
        "clean": True,
    }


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
            "data_catalog",  # data dictionaries and inventory registered in chartbook.toml (no licensed values)
            "site_figures",  # the PNG figures embedded in docs_src/site/results_guide.md
            "report_own_results",
            "extension_outputs",  # the extension tables and figure registered in chartbook.toml
            "extension_robustness",  # robustness table registered in chartbook.toml
        ],
        "clean": True,
    }


def task_replication_table_1():
    """Replicate Table 1 and the shrinkage path on the authors' portfolios"""
    names = [
        "table_1b_replication.csv",
        "table_1b_replication.tex",
        "replication_figure_checks.csv",
        "replication_figure_checks.tex",
        "shrinkage_path_l2.csv",
        "fig3_dual_penalty_oos_r2.png",
        "fig4a_l2_model_selection.png",
        "fig4b_sparsity.png",
        "fig_oos_sharpe_l2.png",
    ]
    return {
        "actions": ["python ./src/replicate_table_1.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": [
            "./src/replicate_table_1.py",
            "./src/scs_estimator.py",
            "./src/replication_tolerances.py",
            "./src/paper_values.py",
            # the authors' posted portfolios, downloaded by `doit pull:kozak`
            DATA_DIR / KOZAK_DIR_NAME / "managed_portfolios_anom_d_50.csv",
        ],
        "task_dep": ["pull:kozak"],
        "clean": True,
    }


def task_data_validation():
    """Run the CRSP data validation checks and write tables/figure to OUTPUT_DIR"""
    names = [
        "validation_results.csv",
        "validation_results.tex",
        "validation_sample_attrition.csv",
        "validation_sample_attrition.tex",
        "validation_monthly_counts.csv",
        "validation_market_return_monthly.csv",
        "validation_figure_caption.tex",
        "validation_eligible_stocks.png",
    ]
    # Every daily CRSP year in the intended sample, so re-pulling any year reruns the checks.
    year_files = [
        DATA_DIR / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
        for year in range(config("START_DATE").year, config("END_DATE").year + 1)
    ]
    return {
        "actions": ["python ./src/calc_data_validation.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": [
            "./src/calc_data_validation.py",
            "./src/validation_tolerances.py",
            DATA_DIR / CRSP_DAILY_MANIFEST_FILE,
            DATA_DIR / CRSP_DSI_FILE,
            *year_files,
        ],
        "task_dep": ["pull:crsp_daily"],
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
    """OPTIONAL: typeset the paper's published values alone as LaTeX tables (paper_table_*.tex).

    The report no longer includes these files: its comparison tables put the paper's values next to
    ours and are written by the replication tasks, so `compile_latex_docs` does not depend on this
    task. It stays for readers who want the published values on their own.
    """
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
        # the full 50-anomaly table is produced by extract_base_portfolios:anom50
        "task_dep": ["extract_base_portfolios:anom50"],
        "clean": True,
    }


def task_update_table_3_and_path():
    """Update (issue #16): Table 3, both panels, and the shrinkage path re-estimated through END_DATE"""
    for panel, name in [("a", "anom50inter"), ("b", "wfr80inter")]:
        path = returns_table_path(name, "own", "daily", data_dir=DATA_DIR)
        stem = f"update_table_3{panel}"
        yield {
            "name": f"table3{panel}",
            "actions": [f'python ./src/update_table_3_and_path.py table3 {panel} "{path}" --output "{OUTPUT_DIR}"'],
            "targets": [OUTPUT_DIR / f"{stem}{suffix}" for suffix in (".csv", ".parquet", ".tex", "_summary.txt")],
            "file_dep": ["./src/update_table_3_and_path.py", "./src/table_3.py", "./src/scs_estimator.py", path],
            "task_dep": [f"table3_portfolios:{panel}"],
            "clean": True,
        }
    path = returns_table_path("anom50", "own", "daily", data_dir=DATA_DIR)
    yield {
        "name": "path",
        "actions": [f'python ./src/update_table_3_and_path.py path "{path}" --output "{OUTPUT_DIR}"'],
        "targets": [
            OUTPUT_DIR / name
            for name in (
                "update_shrinkage_path.csv", "update_shrinkage_path.parquet", "update_shrinkage_path.tex",
                "update_shrinkage_path_summary.txt", "update_fig3_dual_penalty_oos_r2.png",
                "update_fig4a_l2_model_selection.png", "update_fig4b_sparsity.png", "update_fig_oos_sharpe_l2.png",
            )
        ],
        "file_dep": ["./src/update_table_3_and_path.py", "./src/replicate_table_1.py", "./src/scs_estimator.py", path],
        "task_dep": ["extract_base_portfolios:anom50"],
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


def task_extension_outputs():
    """Extension: walk-forward fixed vs rolling kappa, evaluated on the pre-registered windows"""
    names = [
        "extension_metrics.tex", "extension_metrics.parquet", "extension_kappa_path.png",
        "extension_kappa_path.html", "extension_kappa_path.parquet", "extension_summary.txt",
        "extension_metrics_35.tex", "extension_metrics_35.parquet",
    ]
    return {
        "actions": ["python ./src/extension_outputs.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": [
            "./src/extension_outputs.py",
            "./src/walk_forward.py",
            "./src/evaluate_extension.py",
            "./src/extension_spec.py",
            "./src/scs_estimator.py",
            "./src/calc_price_characteristics.py",
            "./src/calc_compustat_characteristics.py",
            returns_table_path("anom50", "own", "daily", data_dir=DATA_DIR),
        ],
        # the 50-anomaly own-build table is produced by extract_base_portfolios:anom50
        "task_dep": ["extract_base_portfolios:anom50"],
        "clean": True,
    }


def task_extension_robustness():
    """Extension: robustness of fixed vs rolling kappa to window, frequency and portfolio set"""
    names = ["extension_robustness.tex", "extension_robustness.parquet", "extension_robustness_summary.txt"]
    return {
        "actions": ["python ./src/extension_robustness.py"],
        "targets": [OUTPUT_DIR / n for n in names],
        "file_dep": [
            "./src/extension_robustness.py",
            "./src/extension_outputs.py",
            "./src/walk_forward.py",
            "./src/evaluate_extension.py",
            "./src/extension_spec.py",
            "./src/validation_tolerances.py",
            OUTPUT_DIR / "anomaly50_validation.csv",
            returns_table_path("anom50", "own", "daily", data_dir=DATA_DIR),
        ],
        "task_dep": ["validate_anomaly50"],
        "clean": True,
    }


###############################################################
## LaTeX report
###############################################################



def task_report_prose():
    """Generate the report's result-dependent sentences (update and extension) from the saved outputs"""
    inputs = [
        "extension_metrics.parquet", "extension_metrics_35.parquet", "extension_robustness.parquet",
        "extension_summary.txt", "extension_robustness_summary.txt",
        "update_summary.txt", "update_table_4.csv",
    ]
    return {
        "actions": ["python ./src/report_prose.py"],
        "file_dep": [
            "./src/report_prose.py",
            "./src/evaluate_extension.py",
            "./src/extension_spec.py",
            *[OUTPUT_DIR / n for n in inputs],
        ],
        "task_dep": ["extension_outputs", "extension_robustness", "update_through_2025"],
        "targets": [OUTPUT_DIR / "report_prose.tex"],
        "clean": True,
    }


def task_compile_latex_docs():
    """Compile the project report to PDF."""
    file_dep = [
        "./reports/report.tex",
        "./reports/bibliography.bib",
        "./reports/my_article_header.sty",
        "./reports/my_common_header.sty",

        # Data validation
        OUTPUT_DIR / "validation_results.tex",
        OUTPUT_DIR / "validation_sample_attrition.tex",
        OUTPUT_DIR / "validation_eligible_stocks.png",
        OUTPUT_DIR / "validation_figure_caption.tex",
        OUTPUT_DIR / "anomaly50_validation.tex",
        OUTPUT_DIR / "anomaly50_validation_detail.tex",

        # FF25 warmup
        *[OUTPUT_DIR / f"{name}.png" for name in FIGURE_NAMES],

        # Table 1 and shrinkage path
        OUTPUT_DIR / "table_1a_replication.tex",
        OUTPUT_DIR / "table_1b_replication.tex",
        OUTPUT_DIR / "fig4a_l2_model_selection.png",
        OUTPUT_DIR / "fig4b_sparsity.png",
        OUTPUT_DIR / "fig3_dual_penalty_oos_r2.png",
        OUTPUT_DIR / "fig_oos_sharpe_l2.png",
        OUTPUT_DIR / "replication_figure_checks.tex",

        # Tables 3 and 4
        OUTPUT_DIR / "table_3a_replication.tex",
        OUTPUT_DIR / "table_3b_replication.tex",
        OUTPUT_DIR / "table_4_replication.tex",
        OUTPUT_DIR / "table_4_wfr.tex",
        OUTPUT_DIR / "table_4_interactions.tex",

        # Update through 2025
        OUTPUT_DIR / "update_table_4.tex",
        OUTPUT_DIR / "update_table_1.tex",
        OUTPUT_DIR / "update_summary.txt",
        OUTPUT_DIR / "update_table_3a.tex",
        OUTPUT_DIR / "update_table_3b.tex",
        OUTPUT_DIR / "update_shrinkage_path.tex",
        OUTPUT_DIR / "update_fig4a_l2_model_selection.png",
        OUTPUT_DIR / "update_fig4b_sparsity.png",
        OUTPUT_DIR / "update_table_3a_summary.txt",
        OUTPUT_DIR / "update_table_3b_summary.txt",
        OUTPUT_DIR / "update_shrinkage_path_summary.txt",

        # Extension and robustness
        OUTPUT_DIR / "extension_kappa_path.png",
        OUTPUT_DIR / "extension_metrics.tex",
        OUTPUT_DIR / "extension_summary.txt",
        OUTPUT_DIR / "extension_metrics_35.tex",
        OUTPUT_DIR / "extension_robustness.tex",
        OUTPUT_DIR / "extension_robustness_summary.txt",

        # Sentences that depend on results, generated from the files above
        OUTPUT_DIR / "report_prose.tex",
    ]

    targets = ["./reports/report.pdf"]

    return {
        # every task that writes a file the report inputs, so `doit` never
        # compiles the report before its tables and figures exist
        "task_dep": [
            "replication_table_1a", "replication_table_1", "replication_table_3",
            "replication_table_4", "report_own_results", "ff25_warmup", "data_validation",
            "update_through_2025", "update_table_3_and_path", "extension_outputs", "extension_robustness",
            "report_prose",
        ],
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


def task_pull_anomaly_inputs():
    """Download the short-interest input for the 50 anomaly characteristics.

    The Compustat annual/quarterly and CRSP listing/share pulls live in
    ``pull:compustat_anomalies`` and ``pull:crsp_listing``.
    """
    datasets = [
        (
            "short_interest",
            "pull_short_interest",
            ["Compustat_short_interest.parquet"],
        ),
    ]

    for name, script, targets in datasets:
        yield {
            "name": name,
            "actions": [
                f"python src/{script}.py",
            ],
            "file_dep": [
                f"src/{script}.py",
                "src/settings.py",
            ],
            "task_dep": ["config"],
            "targets": [DATA_DIR / t for t in targets],
        }


def task_pull_industry_mapping():
    """Download the Fama-French industry classification."""
    from build_anomaly_caches import pull_industry_mapping

    return {
        "actions": [(pull_industry_mapping, [DATA_DIR])],
        "task_dep": ["config"],
        "file_dep": ["src/build_anomaly_caches.py"],
        "targets": [DATA_DIR / "Siccodes49.zip"],
    }


def task_anomaly_caches():
    """Construct intermediate caches for anomaly characteristics."""
    from build_anomaly_caches import (
        build_daily_cache,
        build_share_cache,
        build_industry_cache,
    )
    from calc_short_interest import build_short_interest
    from wrds_outputs import FF_DAILY_FILE

    years = list(range(
        config("START_DATE").year,
        config("END_DATE").year + 1,
    ))

    daily_files = [
        DATA_DIR / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
        for year in years
    ]

    yield {
        "name": "daily",
        "actions": [(build_daily_cache, [DATA_DIR, years])],
        "file_dep": [
            *daily_files,
            DATA_DIR / CRSP_DSI_FILE,
            DATA_DIR / FF_DAILY_FILE,
            "src/build_anomaly_caches.py",
            "src/calc_daily_characteristics.py",
            "src/settings.py",
        ],
        "task_dep": ["pull:crsp_daily"],
        "targets": [
            DATA_DIR / "daily_anomaly_characteristics.parquet",
        ],
    }

    yield {
        "name": "shares",
        "actions": [(build_share_cache, [DATA_DIR])],
        "file_dep": [
            DATA_DIR / "CRSP_monthly_shares.parquet",
            DATA_DIR / "CRSP_listing_dates.parquet",
            "src/build_anomaly_caches.py",
            "src/calc_share_characteristics.py",
            "src/settings.py",
        ],
        "targets": [
            DATA_DIR / "share_anomaly_characteristics.parquet",
        ],
    }

    yield {
        "name": "industry",
        "actions": [(build_industry_cache, [DATA_DIR, years])],
        "task_dep": ["pull:crsp_daily"],
        "file_dep": [
            *daily_files,
            DATA_DIR / "Siccodes49.zip",
            DATA_DIR / "daily_anomaly_characteristics.parquet",
            "src/build_anomaly_caches.py",
            "src/calc_industry_characteristics.py",
            "src/settings.py",
            "src/calc_monthly_panel.py",
        ],
        "targets": [
            DATA_DIR / "industry_anomaly_characteristics.parquet",
        ],
    }

    yield {
        "name": "short_interest",
        "actions": [(build_short_interest, [DATA_DIR])],
        "file_dep": [
            DATA_DIR / "Compustat_short_interest.parquet",
            DATA_DIR / "CRSP_monthly_shares.parquet",
            "src/calc_short_interest.py",
        ],
        "targets": [
            DATA_DIR / "short_interest_characteristic.parquet",
        ],
    }


def task_anomaly50_characteristics():
    """Construct the complete set of 50 anomaly characteristics."""
    from build_anomaly_caches import build_full_cache

    years = list(range(
        config("START_DATE").year,
        config("END_DATE").year + 1,
    ))

    return {
        "actions": [(build_full_cache, [DATA_DIR, years])],
        "task_dep": [
            "pull:crsp_daily",
            "pull:crsp_compustat",
            "pull:compustat_anomalies",
            "pull:crsp_listing",
            "anomaly_caches",
        ],
        "file_dep": [
            DATA_DIR / "Compustat_annual_anomalies.parquet",
            DATA_DIR / "Compustat_quarterly_anomalies.parquet",
            DATA_DIR / "CRSP_Comp_Link_Table.parquet",
            DATA_DIR / "daily_anomaly_characteristics.parquet",
            DATA_DIR / "share_anomaly_characteristics.parquet",
            DATA_DIR / "industry_anomaly_characteristics.parquet",
            DATA_DIR / "short_interest_characteristic.parquet",
            *[
                DATA_DIR / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
                for year in years
            ],
            "src/settings.py",
            "src/build_anomaly_caches.py",
            "src/own_build.py",
            "src/calc_monthly_panel.py",
            "src/calc_price_characteristics.py",
            "src/calc_compustat_panel.py",
            "src/calc_compustat_characteristics.py",
            "src/calc_quarterly_characteristics.py",
        ],
        "targets": [
            DATA_DIR / "anomaly50_characteristics.parquet",
            DATA_DIR / "anomaly50_market_cap.parquet",
        ],
    }


def task_pull_wfr_inputs():
    """Download WRDS financial ratios through the configured end year."""
    end_year = config("END_DATE").year

    return {
        "actions": [
            f"python src/pull_wfr.py --first-year 1970 --last-year {end_year}",
        ],
        "task_dep": ["config"],
        "file_dep": [
            "src/pull_wfr.py",
            "src/settings.py",
        ],
        "targets": [
            DATA_DIR / "WFR" / f"wfr_{year}.parquet"
            for year in range(1970, end_year + 1)
        ],
    }


def task_table3_portfolios():
    """Construct daily anomaly and WFR interaction portfolios."""
    from wrds_outputs import FF_DAILY_FILE
    from returns_table import returns_table_path

    end_year = config("END_DATE").year

    common_deps = [
        "src/settings.py",
        "src/build_table3_inputs.py",
        "src/build_portfolios.py",
        "src/assemble_own_returns_table.py",
        "src/compare_with_posted.py",
        "src/calc_monthly_panel.py",
        "src/own_build.py",
        "src/returns_table.py",
        DATA_DIR / FF_DAILY_FILE,
        *[
            DATA_DIR / "CRSP_daily" / f"CRSP_daily_{year}.parquet"
            for year in range(config("START_DATE").year, end_year + 1)
        ],
    ]

    yield {
        "name": "a",
        "actions": [
            f"python src/build_table3_inputs.py a --end-year {end_year}",
        ],
        "task_dep": ["anomaly50_characteristics"],
        "file_dep": [
            *common_deps,
            DATA_DIR / "anomaly50_characteristics.parquet",
            DATA_DIR / "anomaly50_market_cap.parquet",
        ],
        "targets": [
            returns_table_path(
                "anom50inter", "own", "daily", data_dir=DATA_DIR
            ),
        ],
    }

    yield {
        "name": "b",
        "actions": [
            f"python src/build_table3_inputs.py b --end-year {end_year}",
        ],
        "task_dep": ["pull_wfr_inputs", "pull:crsp_daily"],
        "file_dep": [
            *common_deps,
            "src/pull_wfr.py",
            *[
                DATA_DIR / "WFR" / f"wfr_{year}.parquet"
                for year in range(1970, end_year + 1)
            ],
        ],
        "targets": [
            returns_table_path(
                "wfr80inter", "own", "daily", data_dir=DATA_DIR
            ),
        ],
    }


def task_replication_table_3():
    """Estimate and compare both panels of Table 3."""
    from returns_table import returns_table_path

    for panel, name in [
        ("a", "anom50inter"),
        ("b", "wfr80inter"),
    ]:
        path = returns_table_path(
            name, "own", "daily", data_dir=DATA_DIR
        )

        yield {
            "name": panel,
            "actions": [
                f'python src/table_3.py {panel} "{path}" --output "{OUTPUT_DIR}"',
            ],
            "task_dep": [f"table3_portfolios:{panel}"],
            "file_dep": [
                path,
                "src/table_3.py",
                "src/scs_estimator.py",
                "src/paper_values.py",
                "src/replication_tolerances.py",
                "src/returns_table.py",
            ],
            "targets": [
                OUTPUT_DIR / f"table_3{panel}_{suffix}"
                for suffix in [
                    "comparison.csv",
                    "estimated.csv",
                    "metadata.csv",
                    "replication.tex",
                ]
            ],
        }


def task_extract_base_portfolios():
    """Extract individual portfolios from the interaction datasets."""
    from returns_table import returns_table_path

    for panel, name in [("a", "anom50"), ("b", "wfr80")]:
        yield {
            "name": name,
            "actions": [
                f"python src/extract_base_portfolios.py {name}"
            ],
            "task_dep": [f"table3_portfolios:{panel}"],
            "file_dep": [
                returns_table_path(name + "inter", "own"),
                "src/extract_base_portfolios.py",
                "src/returns_table.py",
                "src/assemble_own_returns_table.py",
                "src/settings.py",
            ],
            "targets": [
                returns_table_path(name, "own")
            ],
        }


def task_validate_anomaly50():
    """Validate all 50 portfolios against the authors' posted returns."""
    from returns_table import returns_table_path

    return {
        "actions": ["python src/validate_anomaly50.py"],
        "task_dep": [
            "extract_base_portfolios:anom50",
            "pull:kozak",
        ],
        "file_dep": [
            returns_table_path("anom50", "own"),
            DATA_DIR / "kozak" / "managed_portfolios_anom_d_50.csv",
            "src/validate_anomaly50.py",
            "src/compare_with_posted.py",
            "src/reference_portfolios.py",
            "src/returns_table.py",
        ],
        "targets": [
            OUTPUT_DIR / "anomaly50_validation.csv"
        ],
    }


def task_replication_table_4_own():
    """Replicate Table 4 using independently built portfolios."""
    from returns_table import returns_table_path

    kozak = DATA_DIR / KOZAK_DIR_NAME

    for name, dependency in [
        ("wfr80", "extract_base_portfolios:wfr80"),
        ("anom50inter", "table3_portfolios:a"),
    ]:
        yield {
            "name": name,
            "actions": [
                f"python src/table_4_own.py {name}"
            ],
            "task_dep": [dependency, "pull:kozak"],
            "file_dep": [
                returns_table_path(name, "own"),
                "src/table_4_own.py",
                "src/table_4.py",
                "src/scs_estimator.py",
                "src/returns_table.py",
                "src/paper_values.py",
                "src/replication_tolerances.py",
                "src/settings.py",
                kozak / "F-F_Research_Data_5_Factors_2x3_daily.csv",
                kozak / "F-F_Momentum_Factor_daily.csv",
            ],
            "targets": [
                OUTPUT_DIR / f"table_4_{name}.csv"
            ],
        }


def task_report_own_results():
    """Generate report and chartbook tables from own-build results."""
    names = [
        "table_3a_comparison",
        "table_3b_comparison",
        "table_4_wfr80",
        "table_4_anom50inter",
        "anomaly50_validation",
    ]

    return {
        "actions": ["python src/report_own_results.py"],
        "task_dep": [
            "replication_table_3",
            "replication_table_4_own",
            "validate_anomaly50",
        ],
        "file_dep": [
            "src/report_own_results.py",
            "src/settings.py",
            *[OUTPUT_DIR / f"{name}.csv" for name in names],
        ],
        "targets": [
            *[OUTPUT_DIR / f"{name}.parquet" for name in names],
            OUTPUT_DIR / "table_4_wfr.tex",
            OUTPUT_DIR / "table_4_interactions.tex",
            OUTPUT_DIR / "anomaly50_validation.tex",
            OUTPUT_DIR / "anomaly50_validation_detail.tex",
        ],
    }


# `doit` with no arguments runs every task except two groups that must be asked for by name:
# publish_site (pushes to GitHub: `doit publish_site`) and pull_optional (downloads that no
# other task uses: `doit pull_optional`).
OPTIONAL_TASKS = ("publish_site", "pull_optional")
DOIT_CONFIG["default_tasks"] = [
    name[len("task_") :]
    for name, value in list(globals().items())
    if name.startswith("task_") and callable(value) and name[len("task_") :] not in OPTIONAL_TASKS
]
