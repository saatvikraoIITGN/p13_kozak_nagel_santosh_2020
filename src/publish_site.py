"""Publish the built ChartBook site (``docs/``) to the ``gh-pages`` branch.

GitHub Pages serves the ``gh-pages`` branch. The site is built locally, by
someone who has run the full pipeline, because most of it (the update, the
extension, the own-build portfolios and the data validation) needs WRDS data
that CI does not have.

Run it with ``doit publish_site``, which builds the site first. This script:

1. checks out ``gh-pages`` in a temporary git worktree (creating the branch,
   with no history, the first time);
2. replaces its contents with ``docs/``, adds ``.nojekyll`` (so GitHub serves
   folders that start with an underscore) and ``source_commit.txt`` (the commit
   of ``main`` the site was built from);
3. commits and pushes ``gh-pages``.

``source_commit.txt`` is what the "site freshness" workflow compares with
``main`` to remind the group to publish again after a merge.

The working tree must be clean, so the recorded commit is the one the site was
really built from.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
BRANCH = "gh-pages"
SOURCE_FILE = "source_commit.txt"


def git(*args, cwd=REPO, check=True):
    """Run a git command and return its stripped stdout."""
    result = subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True)
    return result.stdout.strip()


def working_tree_is_clean():
    """True if there are no uncommitted changes to tracked files."""
    return git("status", "--porcelain", "--untracked-files=no") == ""


def copy_site(docs, destination, source_commit):
    """Replace ``destination``'s contents (except ``.git``) with ``docs`` plus the marker files."""
    destination = Path(destination)
    for item in destination.iterdir():
        if item.name == ".git":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
    shutil.copytree(docs, destination, dirs_exist_ok=True)
    (destination / ".nojekyll").write_text("")
    (destination / SOURCE_FILE).write_text(source_commit + "\n")


def publish(push=True):
    """Copy ``docs/`` to ``gh-pages``, commit and (optionally) push. Returns the source commit."""
    if not (DOCS / "index.html").is_file():
        raise SystemExit("docs/index.html not found: build the site first (doit build_chartbook_site).")
    if not working_tree_is_clean():
        raise SystemExit("Commit or stash your changes first, so the site matches a real commit.")
    source = git("rev-parse", "HEAD")
    git("fetch", "origin", BRANCH, check=False)
    with tempfile.TemporaryDirectory() as tmp:
        worktree = Path(tmp) / "site"
        if git("ls-remote", "--heads", "origin", BRANCH):
            git("worktree", "add", "-B", BRANCH, str(worktree), f"origin/{BRANCH}")
        else:
            git("worktree", "add", "--detach", str(worktree))
            git("checkout", "--orphan", BRANCH, cwd=worktree)
        try:
            copy_site(DOCS, worktree, source)
            git("add", "--all", cwd=worktree)
            if git("status", "--porcelain", cwd=worktree):
                git("commit", "-m", f"Publish site from {source[:7]}", cwd=worktree)
                if push:
                    git("push", "origin", BRANCH, cwd=worktree)
        finally:
            git("worktree", "remove", "--force", str(worktree))
    return source


if __name__ == "__main__":
    commit = publish(push="--no-push" not in sys.argv)
    print(f"Published the site built from {commit[:7]} to {BRANCH}.")
