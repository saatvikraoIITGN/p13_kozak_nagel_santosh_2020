"""The data_validation doit task depends on every daily CRSP year and writes the monthly comparison."""

import runpy
from pathlib import Path

from settings import config


def test_data_validation_task_tracks_every_year_file_and_the_monthly_csv(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(repo_root)
    dodo = runpy.run_path(str(repo_root / "dodo.py"))
    task = dodo["task_data_validation"]()
    deps = {Path(d).name for d in task["file_dep"]}
    first, last = config("START_DATE").year, config("END_DATE").year
    assert {f"CRSP_daily_{y}.parquet" for y in range(first, last + 1)} <= deps  # re-pulling a year reruns it
    assert "CRSP_daily_manifest.json" in deps
    assert "validation_market_return_monthly.csv" in {Path(t).name for t in task["targets"]}
