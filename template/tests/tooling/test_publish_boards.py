"""Checks for committing the boards straight to the base branch."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/tasks"))

import publish_boards  # noqa: E402

boards = publish_boards.boards
TEAMS = """\
teams:
  - id: alpha
    name: Alpha
    mission: test
    id_block: [1000, 1999]
    paths: []
"""
TASK = """\
id: TASK-{n}
title: Task {n}
team: alpha
status: {status}
priority: P2
kind: docs
depends_on: []

## Goal
"""


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def set_task(root, n, status):
    path = root / f"docs/tasks/alpha/TASK-{n}-t.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TASK.format(n=n, status=status), encoding="utf-8")


def set_rule(root, value):
    (root / "docs/project.md").write_text(f"| Setting | Value |\n| --- | --- |\n| Board updates | {value} |\n",
                                          encoding="utf-8")


def push(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    git(root, "push", "-q", "origin", "main")


def tip(root):
    return git(root, "ls-remote", "origin", "main")


@pytest.fixture
def dev(tmp_path, monkeypatch):
    """A clone whose origin allows direct commits and has a claim the boards don't show yet."""
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "origin.git")], check=True)
    dev = tmp_path / "dev"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(dev)], check=True, capture_output=True)
    git(dev, "config", "commit.gpgsign", "false")
    git(dev, "checkout", "-q", "-b", "main")
    (dev / "docs/teams").mkdir(parents=True)
    (dev / "docs/teams/teams.yml").write_text(TEAMS, encoding="utf-8")
    set_rule(dev, "Direct commit")
    for n in (1001, 1002):
        set_task(dev, n, "open")
    (dev / "docs/tasks/README.md").write_text(f"# Tasks\n\n{boards.BEGIN}\n{boards.END}\n", encoding="utf-8")
    boards.main(["--root", str(dev)])
    push(dev, "Start")
    set_task(dev, 1001, "claimed")
    push(dev, "Claim 1001")
    return dev


def test_only_the_boards_are_committed_and_the_checkout_is_left_alone(dev):
    (dev / "notes.txt").write_text("not committed", encoding="utf-8")
    before = git(dev, "rev-parse", "HEAD")
    assert "Updated" in publish_boards.publish(dev, "main")
    assert git(dev, "rev-parse", "HEAD") == before and (dev / "notes.txt").exists()
    assert len(git(dev, "worktree", "list").splitlines()) == 1
    git(dev, "pull", "-q", "origin", "main")
    assert boards.main(["--root", str(dev), "--check"]) == 0
    assert set(git(dev, "show", "--name-only", "--format=").split()) == {
        "docs/tasks/README.md", "docs/tasks/alpha/README.md"}
    published = tip(dev)
    assert "up to date" in publish_boards.publish(dev, "main")
    assert tip(dev) == published


def test_a_change_that_lands_first_is_kept(dev):
    late = iter([1002])

    def race():
        for n in late:
            set_task(dev, n, "claimed")
            push(dev, f"Claim {n}")

    assert "Updated" in publish_boards.publish(dev, "main", before_push=race)
    git(dev, "pull", "-q", "origin", "main")
    assert (dev / "docs/tasks/alpha/README.md").read_text(encoding="utf-8").count("| claimed |") == 2


@pytest.mark.parametrize("value", ["Pull request", "", "Pull request, never a direct commit"])
def test_the_rule_on_the_base_branch_decides(dev, value):
    set_rule(dev, value)
    push(dev, "Change the rule")
    set_rule(dev, "Direct commit")  # an unmerged edit doesn't count
    before = tip(dev)
    with pytest.raises(publish_boards.Refused, match="doesn't allow"):
        publish_boards.publish(dev, "main")
    assert tip(dev) == before


def test_a_protected_branch_sends_you_to_a_pull_request(dev, tmp_path):
    hook = tmp_path / "origin.git/hooks/pre-receive"
    hook.write_text("#!/bin/sh\necho protected >&2\nexit 1\n", encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    with pytest.raises(publish_boards.Refused, match="Use a pull request"):
        publish_boards.publish(dev, "main")


def test_a_bad_task_file_stops_the_update(dev):
    set_task(dev, 1001, "nonsense")
    push(dev, "Break 1001")
    with pytest.raises(publish_boards.Refused, match="TASK-1001"):
        publish_boards.publish(dev, "main")
