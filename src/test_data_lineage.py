"""The data lineage declared in data_lineage.py matches dodo.py, chartbook.toml and the site,
and the registrations of licensed data publish no values."""

import os
import runpy
import tomllib
from pathlib import Path

import polars as pl
import pytest

import build_data_catalog as B
import data_lineage as L

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def tasks():
    cwd = Path.cwd()
    try:
        os.chdir(REPO)
        d = runpy.run_path(str(REPO / "dodo.py"))
        out = {}
        for name, fn in d.items():
            if name.startswith("task_") and callable(fn):
                r = fn()
                for t in [r] if isinstance(r, dict) else list(r):
                    out[name[5:] + (":" + t["name"] if "name" in t else "")] = t
        return out
    finally:
        os.chdir(cwd)


@pytest.fixture(scope="module")
def manifest():
    return tomllib.loads((REPO / "chartbook.toml").read_text())


def _rel(p):
    return Path(os.path.relpath(Path(p).resolve(), REPO)).as_posix()


def _dataset_of(path: str):
    """The dataset whose path (file or folder) contains `path`."""
    for d in L.DATASETS:
        if path == d.path or path.startswith(d.path.rstrip("/") + "/"):
            return d
    return None


def test_folder_datasets_are_declared_not_inferred():
    assert {d.key for d in L.DATASETS if d.is_dir} == {"s0_raw_crsp_daily", "s0_raw_wfr"}
    for d in L.DATASETS:
        assert d.is_dir or Path(d.path).suffix, f"{d.key}: a path without a file extension must set is_dir"


def test_keys_are_unique_and_upstream_exists_and_comes_first():
    keys = [d.key for d in L.DATASETS]
    assert len(keys) == len(set(keys))
    seen = set()
    for d in L.DATASETS:
        for u in L.upstream_ids(d):
            assert u in seen, f"{d.key} lists {u} before it is defined"
        seen.add(d.key)


def test_every_dataset_is_a_target_of_its_task(tasks):
    for d in L.DATASETS:
        assert d.task in tasks, d.task
        targets = {_rel(x) for x in tasks[d.task].get("targets", [])}
        # A dataset that is a folder of year files (CRSP_daily, WFR) is declared by `is_dir`, never inferred
        # from what exists locally. CRSP_daily's task declares its manifest file, not the year files.
        assert any(t == d.path or (d.is_dir and t.startswith(d.path)) for t in targets), (d.key, d.task)


def test_declared_upstream_covers_every_data_file_the_task_reads(tasks):
    for d in L.DATASETS:
        read = {_dataset_of(_rel(x)) for x in tasks[d.task].get("file_dep", []) if "_data/" in str(x)}
        read = {r.key for r in read if r is not None and r.key != d.key}
        assert read <= set(L.upstream_ids(d)), (d.key, read - set(L.upstream_ids(d)))


def test_exhibit_tasks_write_their_tables_and_read_only_declared_datasets(tasks):
    keys = {f"{d.role}_{d.id}" for d in L.DATASETS}
    for key, (task, out) in L.EXHIBIT_TASK.items():
        assert task in tasks, task
        stems = {Path(_rel(x)).with_suffix("").as_posix() for x in tasks[task].get("targets", [])}
        assert Path(out).with_suffix("").as_posix() in stems, (key, out)
        declared = set(L.EXHIBIT_UPSTREAM[key])
        assert declared <= keys
        read = {_dataset_of(_rel(x)) for x in tasks[task].get("file_dep", []) if "_data/" in str(x)}
        read = {f"{r.role}_{r.id}" for r in read if r is not None}
        assert read <= declared, (key, read - declared)


def test_registered_exhibits_and_datasets_are_exactly_the_declared_ones(manifest):
    frames = manifest["dataframes"]
    exhibits = {k for k in frames if k[:2] in {"s1", "s2", "s3", "s4", "s5"}}
    assert exhibits == set(L.EXHIBIT_TASK)
    data = {k for k in frames if k.startswith("s0_")}
    assert data == {d.key for d in L.DATASETS if d.registered} | {B.INVENTORY_KEY}
    for k in exhibits:
        assert B.exhibit_sentence(k) in frames[k]["docs"]


def test_generated_registrations_and_lineage_page_are_current():
    toml = (REPO / "chartbook.toml").read_text()
    assert B.toml_block() in toml, "run: uv run python src/build_data_catalog.py --write-docs"
    page = (REPO / "docs_src/site/data_lineage.md").read_text()
    assert page == B.lineage_markdown(), "run: uv run python src/build_data_catalog.py --write-docs"
    assert "data_lineage" in (REPO / "docs_src/site/index_toc.md").read_text()


def test_licensed_data_is_registered_only_through_a_metadata_table(manifest):
    for d in L.DATASETS:
        if not d.registered:
            continue
        entry = manifest["dataframes"][d.key]
        assert entry["path"] == f"./_output/{d.catalog_name}"
        assert "_data" not in entry["path"]
    for key, entry in manifest["dataframes"].items():
        assert "_data/" not in entry["path"], key
        for field in ("sources", "providers", "access_types", "license", "restrictions", "pull_method", "provider_links"):
            assert entry.get(field), (key, field)


def test_catalog_tables_hold_schema_and_counts_not_values(tmp_path):
    base = tmp_path / "_data"
    base.mkdir()
    pl.DataFrame({"permno": [10107], "date": ["2000-01-03"], "ret": [0.123456789]}).write_parquet(base / "x.parquet")
    ds = L.Dataset("x", "raw", "Secret", "_data/x.parquet", "t", "s.py", "CRSP", "Subscription", "d")
    info = B.describe(ds, tmp_path)
    assert info["rows"] == 1 and info["date_min"] == "2000-01-03"
    L_datasets = L.DATASETS
    try:
        L.DATASETS = (ds,)
        out = tmp_path / "out"
        B.write_catalog(tmp_path, out)
    finally:
        L.DATASETS = L_datasets
    for f in out.glob("*.parquet"):
        blob = pl.read_parquet(f).write_csv()
        assert "0.123456789" not in blob and "10107" not in blob


def test_real_catalog_tables_have_no_value_columns():
    out = REPO / "_output"
    for d in L.DATASETS:
        f = out / d.catalog_name
        if f.exists():
            assert pl.read_parquet(f).columns == ["position", "column", "type"]


def test_every_table_the_report_reads_is_written_by_a_task_the_report_waits_for(tasks):
    """`render_report_tables.py` only re-typesets existing CSVs; the tasks themselves write every .tex."""
    import re

    tex = (REPO / "reports" / "report.tex").read_text()
    wanted = set(re.findall(r"\\PathToOutput/([\w.-]+\.(?:tex|png))", tex))
    assert wanted, "the report should read generated files"
    produced = {}
    for name, t in tasks.items():
        for x in t.get("targets", []):
            if _rel(x).startswith("_output/"):
                produced.setdefault(Path(x).name, set()).add(name)
    compile_task = tasks["compile_latex_docs"]
    waits = {Path(x).name for x in compile_task["file_dep"]}
    for f in sorted(wanted):
        assert f in produced, f"nothing writes {f}"
        assert len(produced[f]) == 1, f"{f} has several producers: {produced[f]}"
        assert f in waits, f"compile_latex_docs does not wait for {f}"
