"""Rebuild the boards and commit them straight to the base branch, if the project allows it.

    python scripts/tasks/publish_boards.py

"Board updates" in docs/project.md, as it is on the base branch, must say "Direct commit". The commit holds
only boards. It is built in a temporary worktree from the newest base branch, so your checkout is left alone.
If another change lands first, the boards are rebuilt from the new tip; nothing is ever force-pushed.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "tasks"))

import boards  # noqa: E402

SETTING = re.compile(r"^\|\s*Board updates\s*\|\s*direct commit\b", re.IGNORECASE | re.MULTILINE)


class Refused(Exception):
    """Why the boards can't be committed directly."""


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise Refused(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def fetch(root: Path, branch: str) -> str:
    git(root, "fetch", "--quiet", "origin", f"refs/heads/{branch}")
    return git(root, "rev-parse", "FETCH_HEAD")


def commit_boards(root: Path, tip: str) -> str | None:
    """A commit on top of tip with current boards, or None if they are current already."""
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder).resolve() / "boards"
        git(root, "worktree", "add", "--quiet", "--detach", str(tree), tip)
        try:
            if not SETTING.search(boards.read_text(tree / "docs/project.md")):
                raise Refused('"Board updates" in docs/project.md doesn\'t allow a direct commit. Use a pull request.')
            files, errors = boards.expected(tree)
            if errors:
                raise Refused("Fix these task files first:\n" + "\n".join(errors))
            stale = boards.stale_views(files)
            if not stale:
                return None
            boards.write(files, stale)
            git(tree, "add", "--", *(p.relative_to(tree).as_posix() for p in stale))
            git(tree, "commit", "--quiet", "-m", "Update task boards")
            return git(tree, "rev-parse", "HEAD")
        finally:
            git(root, "worktree", "remove", "--force", str(tree))


def publish(root: Path, branch: str, attempts: int = 5, before_push: Callable[[], None] = lambda: None) -> str:
    tip = fetch(root, branch)
    for _ in range(attempts):
        commit = commit_boards(root, tip)
        if commit is None:
            return "The boards are up to date."
        before_push()
        try:
            git(root, "push", "--quiet", "origin", f"{commit}:refs/heads/{branch}")
            return f"Updated the boards on {branch} in {commit[:12]}."
        except Refused as reason:
            previous, tip = tip, fetch(root, branch)
            if tip == previous:  # not a race, so a rule or missing access
                raise Refused(f"{branch} didn't accept the commit. Use a pull request.\n{reason}") from None
    raise Refused(f"{branch} kept moving. Run this again.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--branch", default="{{base_branch}}", help="the base branch (default: %(default)s)")
    args = parser.parse_args()
    try:
        print(publish(ROOT, args.branch))
    except Refused as reason:
        print(f"Boards not updated. {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
