"""Tests for the authors' data downloader (network replaced by a fake session)."""

import pytest

from pull_kozak_data import (
    FF_FILES,
    KOZAK_FILES,
    KOZAK_OUTPUT_FILES,
    pull_kozak_data,
    validate_download,
)


class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, content=b"date,rme\n01/02/2000,0.1\n"):
        self.content = content
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        return FakeResponse(self.content)


def test_all_expected_files_are_downloaded(tmp_path):
    session = FakeSession()
    paths = pull_kozak_data(data_dir=tmp_path, session=session)
    assert {p.name for p in paths} == set(KOZAK_OUTPUT_FILES)
    assert len(session.urls) == len(KOZAK_FILES) + len(FF_FILES)
    assert all(p.parent == tmp_path / "kozak" for p in paths)


def test_empty_file_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        validate_download("x.csv", b"  \n")


def test_html_error_page_is_rejected():
    with pytest.raises(ValueError, match="HTML"):
        validate_download("x.csv", b"<!DOCTYPE html><html>404</html>")


def test_wrong_header_is_rejected():
    with pytest.raises(ValueError, match="expected header"):
        validate_download("x.csv", b"foo,bar\n1,2\n", expected_first_cell="date")
