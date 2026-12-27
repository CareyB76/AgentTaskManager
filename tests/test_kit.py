"""Set up a project from the example answers and run its own checks."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]


def setup_project(target, *extra):
    return subprocess.run(
        [sys.executable, str(KIT / "setup/new_project.py"),
         "--answers", str(KIT / "setup/answers.example.json"), "--target", str(target), *extra],
        capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def test_new_project_passes_its_own_checks(repo):
    result = setup_project(repo)
    assert result.returncode == 0, result.stdout + result.stderr

    # Stand in for the example project's own code, which its example check command tests.
    test = repo / "tests/dashboard/test_example.py"
    test.parent.mkdir(parents=True)
    test.write_text("def test_example():\n    pass\n", encoding="utf-8")

    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Set up"], cwd=repo, check=True)
    result = subprocess.run([sys.executable, "scripts/check.py"], cwd=repo, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_every_placeholder_is_filled_in(repo):
    assert setup_project(repo).returncode == 0
    left = {(path.relative_to(repo).as_posix(), name)
            for path in repo.rglob("*")
            if path.is_file() and not {".git", "__pycache__"} & set(path.relative_to(repo).parts)
            for name in re.findall(r"\{\{(\w+)\}\}", path.read_text(encoding="utf-8"))}
    # The dependency graph fills this one in when it runs.
    assert left <= {("scripts/tasks/dependency_graph.py", "commit")}


def test_existing_files_are_kept(repo):
    (repo / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
    result = setup_project(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"
    assert "Skipped 1 files" in result.stdout


def test_dry_run_writes_nothing(repo):
    assert setup_project(repo, "--dry-run").returncode == 0
    assert [path.name for path in repo.iterdir()] == [".git"]
