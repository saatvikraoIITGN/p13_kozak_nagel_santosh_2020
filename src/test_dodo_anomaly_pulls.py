"""The pull tasks for the anomaly data are declared with all of their outputs."""

import runpy
from pathlib import Path

from wrds_outputs import ANOMALY_PULL_OUTPUT_FILES


def test_anomaly_pull_tasks_declare_every_output_file(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(repo_root)
    dodo = runpy.run_path(str(repo_root / "dodo.py"))
    # ff49 is an optional pull (task_pull_optional): nothing reads its output, but it still declares it
    tasks = {t["name"]: t for t in [*dodo["task_pull"](), *dodo["task_pull_optional"]()]}
    declared = {
        Path(target).name
        for name in ("compustat_anomalies", "crsp_listing", "ff49")
        for target in tasks[name]["targets"]
    }
    assert declared == set(ANOMALY_PULL_OUTPUT_FILES)
