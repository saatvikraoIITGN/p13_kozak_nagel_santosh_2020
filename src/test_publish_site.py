"""Tests for publishing the site: what lands on gh-pages, and that plain `doit` never publishes."""

import os
import runpy
from pathlib import Path

import publish_site as ps

REPO = Path(__file__).resolve().parents[1]


def test_copy_site_replaces_old_files_and_adds_the_marker_files(tmp_path):
    docs = tmp_path / "docs"
    (docs / "_static").mkdir(parents=True)
    (docs / "index.html").write_text("new")
    (docs / "_static" / "style.css").write_text("css")
    site = tmp_path / "site"
    (site / ".git").mkdir(parents=True)
    (site / ".git" / "HEAD").write_text("keep")
    (site / "stale.html").write_text("old")

    ps.copy_site(docs, site, "abc1234")

    assert (site / "index.html").read_text() == "new"
    assert (site / "_static" / "style.css").is_file()
    assert not (site / "stale.html").exists()  # pages removed from the site disappear
    assert (site / ".git" / "HEAD").read_text() == "keep"
    assert (site / ".nojekyll").is_file()  # GitHub Pages then serves _static
    assert (site / ps.SOURCE_FILE).read_text().strip() == "abc1234"


def test_plain_doit_runs_every_task_except_publish_site_and_the_optional_pulls():
    cwd = Path.cwd()
    try:
        os.chdir(REPO)
        dodo = runpy.run_path(str(REPO / "dodo.py"))
    finally:
        os.chdir(cwd)
    tasks = {name[5:] for name, value in dodo.items() if name.startswith("task_") and callable(value)}
    defaults = set(dodo["DOIT_CONFIG"]["default_tasks"])
    assert "publish_site" in tasks and "publish_site" not in defaults
    assert "pull_optional" in tasks and "pull_optional" not in defaults
    assert defaults == tasks - {"publish_site", "pull_optional"}
