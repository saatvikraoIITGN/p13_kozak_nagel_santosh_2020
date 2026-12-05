"""Tests for the PyDoit task declarations."""

import importlib

from wrds_outputs import CRSP_COMPUSTAT_OUTPUT_FILES


def test_crsp_compustat_task_declares_all_outputs():
    dodo = importlib.import_module("dodo")
    task = next(task for task in dodo.task_pull() if task["name"] == "crsp_compustat")

    assert task["targets"] == [
        dodo.DATA_DIR / filename for filename in CRSP_COMPUSTAT_OUTPUT_FILES
    ]
