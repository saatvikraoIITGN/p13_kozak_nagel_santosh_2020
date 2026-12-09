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
    build = dodo["task_own_build_returns_table"]()
    assert [Path(t).name for t in build["targets"]] == ["returns_anom50_own_daily.parquet"]
    inputs = {Path(d).name for d in build["file_dep"]}
    assert {"CRSP_daily_manifest.json", "Compustat_annual_anomalies.parquet", "CRSP_Comp_Link_Table.parquet",
            "FF_factors_daily.parquet", "own_build.py"} <= inputs
    update = dodo["task_update_through_2025"]()
    assert {Path(d).name for d in update["file_dep"]} >= {"returns_anom50_own_daily.parquet", "FF5_factors_daily.parquet"}
    assert {"update_table_4.csv", "update_summary.txt"} <= {Path(t).name for t in update["targets"]}
