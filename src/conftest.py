"""Shared pytest configuration: tests that need the authors' posted data.

Mark a test with ``@pytest.mark.reference_data("file.csv", ...)`` when it reads
files that ``doit pull:kozak`` downloads into ``_data/kozak``. These files are
public and need no credentials.

- Locally, a marked test is skipped if any of its files is missing.
- With ``REQUIRE_REFERENCE_DATA=1`` (set in CI after the download step), a
  missing file fails the test instead, so CI cannot pass by quietly skipping
  the replication checks.

Tests that need WRDS are not affected and keep their own skip logic.
"""

import os

import pytest

from pull_kozak_data import kozak_dir


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "reference_data(*filenames): needs the authors' files in _data/kozak "
        "(doit pull:kozak).",
    )


def pytest_runtest_setup(item):
    marker = item.get_closest_marker("reference_data")
    if marker is None:
        return
    missing = [name for name in marker.args if not (kozak_dir() / name).is_file()]
    if not missing:
        return
    message = (
        f"Missing the authors' files in {kozak_dir()}: {', '.join(missing)}. "
        "Run `doit pull:kozak` (no credentials needed)."
    )
    if os.environ.get("REQUIRE_REFERENCE_DATA") == "1":
        pytest.fail(message, pytrace=False)
    pytest.skip(message)
