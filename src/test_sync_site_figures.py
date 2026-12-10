"""The website's static figures are copied from _output at build time, not committed."""

import os
import re
import runpy
from pathlib import Path

import pytest

from sync_site_figures import SITE_FIGURES, sync_site_figures

REPO = Path(__file__).resolve().parents[1]


def test_copies_present_figures_and_reports_missing(tmp_path):
    output, dest = tmp_path / "out", tmp_path / "dest"
    output.mkdir()
    (output / SITE_FIGURES[0]).write_bytes(b"png")
    missing = sync_site_figures(output, dest)
    assert (dest / SITE_FIGURES[0]).read_bytes() == b"png"
    assert missing == list(SITE_FIGURES[1:])


def test_results_guide_embeds_exactly_the_synced_figures():
    guide = (REPO / "docs_src" / "site" / "results_guide.md").read_text()
    embedded = set(re.findall(r"\(figures/([^)]+\.png)\)", guide))
    assert embedded == set(SITE_FIGURES)


@pytest.fixture(scope="module")
def dodo():
    cwd = Path.cwd()
    try:
        os.chdir(REPO)
        yield runpy.run_path(str(REPO / "dodo.py"))
    finally:
        os.chdir(cwd)


def test_every_synced_figure_is_produced_by_a_task_and_the_site_waits_for_the_copy(dodo):
    output_dir = Path(dodo["OUTPUT_DIR"])
    produced = {
        Path(t).resolve()
        for name, function in dodo.items()
        if name.startswith("task_") and callable(function)
        for task in ([function()] if isinstance(function(), dict) else list(function()))
        for t in task.get("targets", [])
    }
    missing = [n for n in SITE_FIGURES if (output_dir / n).resolve() not in produced]
    assert not missing, f"No doit task writes these figures: {missing}"
    assert "site_figures" in dodo["task_build_chartbook_site"]()["task_dep"]


def test_optional_pulls_are_not_default_tasks_and_nothing_depends_on_them(dodo):
    """pull_optional (CRSP monthly stock, FF49 ranges) is run by name only, and no default task uses its outputs."""
    defaults = dodo["DOIT_CONFIG"]["default_tasks"]
    assert "pull_optional" not in defaults and "publish_site" not in defaults
    assert "pull" in defaults and "build_chartbook_site" in defaults

    optional = list(dodo["task_pull_optional"]())
    assert {t["name"] for t in optional} == {"crsp_stock", "ff49"}
    optional_targets = {Path(x).resolve() for t in optional for x in t["targets"]}

    for name, function in dodo.items():
        if not (name.startswith("task_") and callable(function)) or name == "task_pull_optional":
            continue
        result = function()
        for task in [result] if isinstance(result, dict) else list(result):
            used = {Path(x).resolve() for x in task.get("file_dep", []) if not str(x).endswith(".py")}
            assert not used & optional_targets, f"{name} reads an output of an optional pull"
            assert not any(str(d).startswith("pull_optional") for d in task.get("task_dep", []))
