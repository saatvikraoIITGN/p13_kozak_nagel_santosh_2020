"""Shell commands built in dodo.py keep paths with spaces as one argument.

On Windows the project often lives under a folder with a space in it
(``C:\\Users\\Jane Doe\\...``). Unquoted, such a path is split into two
arguments and, for example, the notebook HTML is written to the wrong folder
(found in the review of #76).
"""

import os
import runpy
import shlex
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _dodo():
    cwd = Path.cwd()
    try:
        os.chdir(REPO)
        return runpy.run_path(str(REPO / "dodo.py"))
    finally:
        os.chdir(cwd)


def test_notebook_commands_keep_paths_with_spaces_together():
    dodo = _dodo()
    notebook = "/tmp/my project/src/01_tour.ipynb"
    out = "/tmp/my project/_output"
    html = shlex.split(dodo["jupyter_to_html"](notebook, out))
    assert f"--output-dir={out}" in html and notebook in html
    assert notebook in shlex.split(dodo["jupyter_execute_notebook"](notebook))
    assert notebook in shlex.split(dodo["jupyter_clear_output"](notebook))
    md = shlex.split(dodo["jupyter_to_md"](notebook, out))
    assert f"--output-dir={out}" in md and notebook in md


def test_move_command_keeps_paths_with_spaces_together(tmp_path):
    dodo = _dodo()
    target = tmp_path / "out folder"
    source = Path("/tmp/my project/a.ipynb")
    parts = shlex.split(dodo["mv"](source, target), posix=os.name != "nt")
    parts = [part.strip('"') for part in parts]
    assert str(source) in parts and str(target) in parts
