"""Tests for the PyDoit task declarations."""

import runpy
from pathlib import Path

from wrds_outputs import CRSP_COMPUSTAT_OUTPUT_FILES


def test_crsp_compustat_task_declares_all_outputs(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(repo_root)
    dodo = runpy.run_path(str(repo_root / "dodo.py"))
    task = next(
        task for task in dodo["task_pull"]() if task["name"] == "crsp_compustat"
    )

    assert task["targets"] == [
        dodo["DATA_DIR"] / filename for filename in CRSP_COMPUSTAT_OUTPUT_FILES
    ]
