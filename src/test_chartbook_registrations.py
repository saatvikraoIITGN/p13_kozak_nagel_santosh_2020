"""Every output registered in chartbook.toml is built by doit before the site.

A clean clone runs `doit`, which builds tasks in dependency order. If the site
task does not depend on a registered dataframe, chart or notebook, the site can
be built first and show that entry as "not built" (found in issue #49).
"""

import os
import runpy
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def dodo():
    cwd = Path.cwd()
    try:
        os.chdir(REPO)
        yield runpy.run_path(str(REPO / "dodo.py"))
    finally:
        os.chdir(cwd)


def _tasks(dodo):
    """All task dicts, with generator tasks expanded."""
    out = {}
    for name, function in dodo.items():
        if not (name.startswith("task_") and callable(function)):
            continue
        result = function()
        for task in [result] if isinstance(result, dict) else list(result):
            out[f"{name[5:]}:{task.get('name', '')}"] = task
    return out


def test_every_registered_output_is_a_target_of_some_task(dodo):
    targets = {Path(t).resolve() for task in _tasks(dodo).values() for t in task.get("targets", [])}
    registered = dodo["chartbook_output_files"]()
    assert registered, "chartbook.toml registers no outputs"
    missing = [str(p) for p in registered if Path(p).resolve() not in targets]
    assert not missing, f"Registered in chartbook.toml but no doit task builds them: {missing}"


def test_the_site_task_depends_on_every_registered_output(dodo):
    site = _tasks(dodo)["build_chartbook_site:"]
    deps = {Path(d).resolve() for d in site["file_dep"]}
    missing = [str(p) for p in dodo["chartbook_output_files"]() if Path(p).resolve() not in deps]
    assert not missing, f"The site can be built before these outputs exist: {missing}"
