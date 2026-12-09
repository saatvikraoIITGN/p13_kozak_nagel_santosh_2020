"""The own-build and update tasks are declared with their real inputs and outputs."""

import runpy
from pathlib import Path


def _tasks(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(repo_root)
    return runpy.run_path(str(repo_root / "dodo.py"))


def test_pipeline_tasks_declare_inputs_and_outputs(monkeypatch):
    dodo = _tasks(monkeypatch)
    pull = dodo["task_pull_ff_daily"]()
    assert {Path(t).name for t in pull["targets"]} == {"FF_factors_daily.parquet", "FF5_factors_daily.parquet"}
    assert "task_own_build_returns_table" not in dodo  # the 50-anomaly table has one producer
    base = {t["name"]: t for t in dodo["task_extract_base_portfolios"]()}["anom50"]
    assert [Path(t).name for t in base["targets"]] == ["returns_anom50_own_daily.parquet"]
    update = dodo["task_update_through_2025"]()
    assert {Path(d).name for d in update["file_dep"]} >= {"returns_anom50_own_daily.parquet", "FF5_factors_daily.parquet"}
    assert {"update_table_4.csv", "update_summary.txt"} <= {Path(t).name for t in update["targets"]}
