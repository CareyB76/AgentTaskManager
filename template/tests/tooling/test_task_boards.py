"""Checks for the generated task boards."""
import fnmatch
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("boards", ROOT / "scripts/tasks/boards.py")
boards = importlib.util.module_from_spec(spec)
sys.modules["boards"] = boards
spec.loader.exec_module(boards)

import dependency_graph  # noqa: E402

TEAMS_YML = """\
teams:
  - id: alpha
    name: Alpha
    mission: test
    id_block: [1000, 1999]
    paths: []
"""

HEADER = """\
id: TASK-{n}
title: Task {n}
team: {team}
phase: 5
status: {status}
priority: {priority}
kind: code
owner:
branch:
depends_on: [{deps}]
claimed_at:

## Goal
"""


def make_repo(tmp_path, tasks):
    (tmp_path / "docs/teams").mkdir(parents=True)
    (tmp_path / "docs/teams/teams.yml").write_text(TEAMS_YML)
    (tmp_path / "docs/skills").mkdir()
    for skill in boards.taskfile.OPTIONAL_KINDS.values():
        (tmp_path / "docs/skills" / skill).write_text("")
    (tmp_path / "docs/tasks").mkdir(parents=True)
    (tmp_path / "docs/tasks/README.md").write_text(f"# Tasks\n\n{boards.BEGIN}\n{boards.END}\n")
    for rel, fields in tasks.items():
        p = tmp_path / "docs/tasks" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        values = {"team": "alpha", "status": "open", "priority": "P2", "deps": ""} | fields
        p.write_text(HEADER.format(**values))
    return tmp_path


def test_repo_tasks_are_filed_correctly():
    _, errors = boards.expected(ROOT)
    assert not errors, "\n".join(errors)


def test_template_is_not_loaded_as_a_task(tmp_path, monkeypatch):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    (root / "docs/tasks/Task-Template.md").write_text("id: TASK-<number>\n")
    # Match as Windows does, on any system.
    monkeypatch.setattr(Path, "rglob", lambda folder, pattern: [
        p for p in folder.glob("**/*") if fnmatch.fnmatchcase(p.name.lower(), pattern.lower())])
    assert [task.id for task in boards.load_tasks(root)] == ["TASK-1001"]


def test_validate_ignores_stale_views_but_fails_bad_headers(tmp_path):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    boards.main(["--root", str(root)])
    (root / "docs/tasks/alpha/TASK-1002-b.md").write_text(HEADER.format(
        n=1002, team="alpha", status="open", priority="P2", deps=""))
    assert boards.main(["--root", str(root), "--check"]) == 1
    assert boards.main(["--root", str(root), "--validate"]) == 0
    (root / "docs/tasks/alpha/TASK-1003-c.md").write_text(HEADER.format(
        n=1003, team="alpha", status="open", priority="high", deps=""))
    assert boards.main(["--root", str(root), "--validate"]) == 1


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                    "-c", "core.autocrlf=false", *args], cwd=root, check=True, capture_output=True)


def test_dependency_report_uses_committed_prerequisites(tmp_path):
    root = make_repo(tmp_path, {
        "alpha/done/TASK-1000-done.md": {"n": 1000, "status": "done"},
        "alpha/TASK-1001-open.md": {"n": 1001, "deps": "TASK-1000"},
        "alpha/TASK-1002-claimed.md": {"n": 1002, "status": "claimed", "deps": "TASK-1001"},
        "alpha/TASK-1003-deferred.md": {"n": 1003, "status": "deferred", "deps": "TASK-1001"},
        "alpha/TASK-1004-blocked.md": {"n": 1004, "status": "blocked", "deps": "TASK-1002, TASK-1003"},
        "alpha/TASK-1005-review.md": {"n": 1005, "status": "review"},
    })
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "snapshot")
    (root / "docs/tasks/alpha/TASK-1002-claimed.md").unlink()

    rev, date, tasks = dependency_graph.read_snapshot(root, "HEAD")
    document = dependency_graph.render(rev, date, tasks)

    assert 'id="TASK-1000"' not in document
    assert f"/blob/{rev}/docs/tasks/alpha/done/TASK-1000-done.md" in document
    assert 'data-from="TASK-1001" data-to="TASK-1002"' in document
    assert 'data-from="TASK-1002" data-to="TASK-1001"' not in document
    assert "4 unfinished dependency links" in document
    assert "Open tasks with no unfinished declared prerequisites: 1." in document
    assert "Isolated tasks (1)" in document
    assert "(open): 2 direct, 3 total downstream" in document
    assert "Longest declared sequence: 3 unfinished tasks" in document


@pytest.mark.parametrize(("deps", "other_deps", "error"), [
    ("TASK-1999", "", "unknown prerequisite\\(s\\): TASK-1999"),
    ("TASK-1002", "TASK-1001", "unfinished dependency cycle"),
])
def test_dependency_report_rejects_invalid_graph(tmp_path, deps, other_deps, error):
    root = make_repo(tmp_path, {
        "alpha/TASK-1001-a.md": {"n": 1001, "deps": deps},
        "alpha/TASK-1002-b.md": {"n": 1002, "deps": other_deps},
    })
    with pytest.raises(ValueError, match=error):
        dependency_graph.render("test-rev", "date", boards.load_tasks(root))


def test_generated_boards_pass_the_check(tmp_path):
    root = make_repo(tmp_path, {
        "alpha/TASK-1001-a.md": {"n": 1001, "deps": "TASK-1000", "priority": "P1"},
        "alpha/TASK-1002-b.md": {"n": 1002, "priority": "P0"},
        "alpha/done/TASK-1000-c.md": {"n": 1000, "status": "done"},
    })
    assert boards.main(["--root", str(root)]) == 0
    assert boards.main(["--root", str(root), "--check"]) == 0
    board = (root / "docs/tasks/alpha/README.md").read_text()
    assert board.index("TASK-1002") < board.index("TASK-1001"), "P0 sorts first"
    assert "TASK-1000" not in board.split("## Active")[1].split("Waiting on")[1]
    assert "TASK-1000" in (root / "docs/tasks/alpha/done/README.md").read_text()
    assert "TASK-1002" in (root / "docs/tasks/README.md").read_text()


def test_stalled_tasks_are_listed_before_open_ones_and_counted(tmp_path):
    root = make_repo(tmp_path, {
        "alpha/TASK-1001-a.md": {"n": 1001, "priority": "P1"},
        "alpha/TASK-1002-b.md": {"n": 1002, "priority": "P1"},
    })
    assert boards.main(["--root", str(root)]) == 0
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")

    task = root / "docs/tasks/alpha/TASK-1002-b.md"
    task.write_text(task.read_text().replace("status: open", "status: stalled"))
    assert boards.main(["--root", str(root), "--validate"]) == 0
    assert boards.main(["--root", str(root)]) == 0
    assert boards.main(["--root", str(root), "--check"]) == 0
    board = (root / "docs/tasks/alpha/README.md").read_text()
    assert board.index("TASK-1002") < board.index("TASK-1001")
    assert "| Alpha | [alpha/](alpha/README.md) | 0 | 1 | 0 | 1 | 0 | 0 | 0 |" in (
        root / "docs/tasks/README.md").read_text()


def test_check_fails_when_a_board_is_stale(tmp_path):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    boards.main(["--root", str(root)])
    (root / "docs/tasks/alpha/TASK-1002-b.md").write_text(HEADER.format(
        n=1002, team="alpha", status="open", priority="P2", deps=""))
    assert boards.main(["--root", str(root), "--check"]) == 1


def test_misfiled_tasks_are_reported(tmp_path):
    root = make_repo(tmp_path, {
        "alpha/TASK-1001-done-outside.md": {"n": 1001, "status": "done"},
        "alpha/done/TASK-1002-open-inside.md": {"n": 1002},
        "alpha/TASK-1003-wrong-team.md": {"n": 1003, "team": "beta"},
        "alpha/TASK-1004-bad-priority.md": {"n": 1004, "priority": "high"},
        "alpha/TASK-2000-outside-block.md": {"n": 2000},
        "alpha/TASK-1005-unknown-dep.md": {"n": 1005, "deps": "TASK-9"},
        "TASK-1006-flat.md": {"n": 1006},
    })
    _, errors = boards.expected(root)
    text = "\n".join(errors)
    for expected in (
        "TASK-1001-done-outside.md: status done outside done/",
        "TASK-1002-open-inside.md: status open inside done/",
        "TASK-1003-wrong-team.md: team: is 'beta'",
        "TASK-1004-bad-priority.md: priority must be",
        "TASK-2000-outside-block.md: id outside alpha's block",
        "TASK-1005-unknown-dep.md: depends on unknown TASK-9",
        "TASK-1006-flat.md: not in a team folder",
    ):
        assert expected in text


def test_bad_ids_are_reported_not_crashed_on(tmp_path, capsys):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    good = HEADER.format(n=1002, team="alpha", status="open", priority="P2", deps="")
    (root / "docs/tasks/alpha/TASK-1002-no-id.md").write_text(good.replace("id: TASK-1002\n", ""))
    (root / "docs/tasks/alpha/TASK-1003-bad-id.md").write_text(good.replace("TASK-1002", "TASK-x"))
    assert boards.main(["--root", str(root)]) == 1
    assert boards.main(["--root", str(root), "--check"]) == 1
    err = capsys.readouterr().err
    assert "TASK-1002-no-id.md: file name does not match id ''" in err
    assert "TASK-1003-bad-id.md: file name does not match id 'TASK-x'" in err
    assert "Traceback" not in err
    board = (root / "docs/tasks/alpha/README.md").read_text()
    assert "TASK-1001" in board and "no-id" not in board and "bad-id" not in board


def test_bom_file_and_hash_in_title(tmp_path):
    root = make_repo(tmp_path, {})
    (root / "docs/tasks/alpha").mkdir()
    text = HEADER.format(n=1001, team="alpha", status="open", priority="P2", deps="")
    text = text.replace("title: Task 1001", "title: Fix issue #12 in C# build")
    text = text.replace("status: open", "status: open   # a comment")
    (root / "docs/tasks/alpha/TASK-1001-a.md").write_bytes(b"\xef\xbb\xbf" + text.encode())
    assert boards.main(["--root", str(root)]) == 0
    assert boards.main(["--root", str(root), "--check"]) == 0
    board = (root / "docs/tasks/alpha/README.md").read_text()
    assert "| open | Fix issue #12 in C# build |" in board


@pytest.mark.parametrize(
    "header, message",
    [
        pytest.param("depends_on: [1001]", "depends_on entries must be TASK-<n>", id="bare-id"),
        pytest.param(
            "depends_on: []\ncontext:\n  - docs/a.md", "header line 12 is not", id="yaml-list"
        ),
    ],
)
def test_validate_rejects_headers_the_parser_would_drop(tmp_path, header, message):
    # Both forms used to pass while losing dependencies or context entries.
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001},
                                "alpha/TASK-1002-b.md": {"n": 1002}})
    path = root / "docs/tasks/alpha/TASK-1002-b.md"
    path.write_text(path.read_text().replace("depends_on: []", header))
    _, errors = boards.expected(root)
    assert [e for e in errors if message in e and "TASK-1002" in e], errors
    assert boards.main(["--check", "--root", str(root)]) == 1


def make_research(root, n, status="open", verdict=None, deps=""):
    folder = root / "docs/tasks/alpha" / ("done" if status == "done" else "")
    folder.mkdir(parents=True, exist_ok=True)
    text = HEADER.format(n=n, team="alpha", status=status, priority="P0", deps=deps)
    text = text.replace("kind: code", "kind: research")
    if verdict is not None:
        text = text.replace("claimed_at:", f"claimed_at:\nverdict: {verdict}")
    (folder / f"TASK-{n}-idea.md").write_text(text)


@pytest.mark.parametrize("status, verdict, message", [
    ("open", None, None),
    ("review", "next", None),
    ("done", "take-now", None),
    ("done", None, "finished research needs a verdict"),
    ("review", "maybe", "verdict must be one of"),
])
def test_research_ends_with_a_known_verdict(tmp_path, capsys, status, verdict, message):
    root = make_repo(tmp_path, {})
    make_research(root, 1001, status, verdict)
    assert boards.main(["--root", str(root), "--validate"]) == (1 if message else 0)
    assert (message or "") in capsys.readouterr().err


def test_only_research_has_a_verdict(tmp_path, capsys):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    path = root / "docs/tasks/alpha/TASK-1001-a.md"
    path.write_text(path.read_text().replace("claimed_at:", "claimed_at:\nverdict: next"))
    assert boards.main(["--root", str(root), "--validate"]) == 1
    assert "only for kind: research" in capsys.readouterr().err


@pytest.mark.parametrize("verdict", boards.taskfile.VERDICTS)
@pytest.mark.parametrize("dependent", ["open", "claimed", "deferred"])
def test_a_dropped_idea_does_not_release_its_tasks(tmp_path, capsys, verdict, dependent):
    root = make_repo(tmp_path, {"alpha/TASK-1002-b.md": {"n": 1002, "status": dependent, "deps": "TASK-1001"}})
    make_research(root, 1001, "done", verdict)
    fails = verdict in ("park", "reject") and dependent != "deferred"
    assert boards.main(["--root", str(root), "--validate"]) == (1 if fails else 0)
    assert ("would release TASK-1002" in capsys.readouterr().err) == fails


def test_research_is_listed_and_counted_apart_from_build_work(tmp_path):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001, "priority": "P0"}})
    make_research(root, 1002, "review", "park")
    make_research(root, 1003, "done", "reject")
    assert boards.main(["--root", str(root)]) == 0
    board = (root / "docs/tasks/alpha/README.md").read_text()
    active, research = board.split("## Research")
    assert "TASK-1001" in active and "TASK-1002" not in active
    assert "| P0 | review | Task 1002 | park |" in research
    assert "(date not recorded, reject)" in (root / "docs/tasks/alpha/done/README.md").read_text()
    index = (root / "docs/tasks/README.md").read_text()
    assert "| 1 | 1 | 0 | 0 | 0 | 0 | 1 | 1 |" in index
    assert "TASK-1002" not in index  # not a P0 to build


@pytest.mark.parametrize("status, result, message", [
    ("open", "", None),
    ("blocked", "fail", None),
    ("done", "pass", None),
    ("done", "fail", "needs result: pass"),
    ("done", "", "needs result: pass"),
    ("review", "maybe", "result must be one of"),
])
def test_only_a_passed_bench_test_is_done(tmp_path, capsys, status, result, message):
    rel = "alpha/done/TASK-1001-a.md" if status == "done" else "alpha/TASK-1001-a.md"
    root = make_repo(tmp_path, {rel: {"n": 1001, "status": status}})
    path = root / "docs/tasks" / rel
    path.write_text(path.read_text().replace("kind: code", f"kind: bench\nresult: {result}"))
    assert boards.main(["--root", str(root), "--validate"]) == (1 if message else 0)
    assert (message or "") in capsys.readouterr().err


@pytest.mark.parametrize("kind", boards.taskfile.OPTIONAL_KINDS)
def test_a_kind_needs_its_optional_part(tmp_path, capsys, kind):
    root = make_repo(tmp_path, {"alpha/TASK-1001-a.md": {"n": 1001}})
    path = root / "docs/tasks/alpha/TASK-1001-a.md"
    path.write_text(path.read_text().replace("kind: code", f"kind: {kind}"))
    assert boards.main(["--root", str(root), "--validate"]) == 0
    (root / "docs/skills" / boards.taskfile.OPTIONAL_KINDS[kind]).unlink()
    assert boards.main(["--root", str(root), "--validate"]) == 1
    assert "needs an optional part" in capsys.readouterr().err


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


@pytest.fixture
def branch(tmp_path):
    """A work branch whose base has two tasks and current boards."""
    root = make_repo(tmp_path, {f"alpha/TASK-{n}-t.md": {"n": n} for n in (1001, 1002)})
    boards.main(["--root", str(root)])
    git(root, "init", "-q")
    git(root, "checkout", "-q", "-b", "base")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "base")
    git(root, "checkout", "-q", "-b", "work")
    return root


def set_status(root, n, status):
    path = root / f"docs/tasks/alpha/TASK-{n}-t.md"
    path.write_text(path.read_text().replace("status: open", f"status: {status}"))


def validate(root):
    return boards.main(["--root", str(root), "--validate", "--base", "base"])


def test_a_branch_may_change_tasks_but_not_boards(branch, capsys):
    set_status(branch, 1001, "review")
    assert validate(branch) == 0
    index = branch / "docs/tasks/README.md"
    index.write_text("Our own words.\n" + index.read_text())
    assert validate(branch) == 0, "the hand-written part of the index is not a board"
    boards.main(["--root", str(branch)])
    git(branch, "add", "-A")
    git(branch, "commit", "-qm", "work")
    assert validate(branch) == 1
    assert "docs/tasks/alpha/README.md: boards change only in a board update" in capsys.readouterr().err


def finish(root, n):
    set_status(root, n, "done")
    (root / "docs/tasks/alpha/done").mkdir(exist_ok=True)
    git(root, "mv", f"docs/tasks/alpha/TASK-{n}-t.md", f"docs/tasks/alpha/done/TASK-{n}-t.md")


def test_tasks_finished_in_parallel_merge_and_one_update_catches_the_boards_up(branch):
    for n in (1001, 1002):
        git(branch, "checkout", "-q", "-b", f"task-{n}", "work")
        set_status(branch, n, "review")
        git(branch, "commit", "-qam", f"Work on {n}")
    git(branch, "checkout", "-q", "base")
    for n in (1001, 1002):
        git(branch, "merge", "-q", "--no-ff", "--no-edit", f"task-{n}")  # fails on a conflict
    git(branch, "checkout", "-q", "-B", "work")
    for n in (1001, 1002):
        path = branch / f"docs/tasks/alpha/TASK-{n}-t.md"
        path.write_text(path.read_text().replace("status: review", "status: open"))
        finish(branch, n)
    boards.main(["--root", str(branch)])
    assert validate(branch) == 0
    git(branch, "add", "-A")
    git(branch, "commit", "-qm", "Update the task boards")
    assert validate(branch) == 0
    assert boards.main(["--root", str(branch), "--check"]) == 0


@pytest.mark.parametrize("extra", ["claim", "new task", "code"])
def test_a_board_update_may_only_finish_tasks(branch, extra):
    finish(branch, 1001)
    if extra == "claim":
        set_status(branch, 1002, "claimed")
    elif extra == "new task":
        (branch / "docs/tasks/alpha/TASK-1003-t.md").write_text(
            HEADER.format(n=1003, team="alpha", status="open", priority="P2", deps=""))
    else:
        (branch / "code.py").write_text("")
    boards.main(["--root", str(branch)])
    assert validate(branch) == 1


def test_a_board_update_must_match_the_headers(branch):
    finish(branch, 1001)
    boards.main(["--root", str(branch)])
    assert validate(branch) == 0
    board = branch / "docs/tasks/alpha/README.md"
    board.write_text(board.read_text() + "by hand\n")
    assert validate(branch) == 1


def test_newer_boards_on_the_base_are_not_the_branchs_edits(branch):
    set_status(branch, 1001, "review")
    git(branch, "commit", "-qam", "work")
    git(branch, "checkout", "-q", "base")
    set_status(branch, 1002, "claimed")
    boards.main(["--root", str(branch)])
    git(branch, "commit", "-qam", "claim and boards")
    git(branch, "checkout", "-q", "work")
    assert validate(branch) == 0
    git(branch, "merge", "-q", "--no-commit", "base")
    assert validate(branch) == 0
    git(branch, "commit", "-qm", "merge")
    assert validate(branch) == 0


def test_show_prints_the_current_board_and_writes_nothing(branch, capsys):
    set_status(branch, 1001, "review")
    before = (branch / "docs/tasks/alpha/README.md").read_text()
    assert boards.main(["--root", str(branch), "--show", "alpha"]) == 0
    assert "| review | Task 1001 |" in capsys.readouterr().out
    assert boards.main(["--root", str(branch), "--show"]) == 0
    assert "| Alpha |" in capsys.readouterr().out
    assert boards.main(["--root", str(branch), "--show", "nobody"]) == 1
    assert (branch / "docs/tasks/alpha/README.md").read_text() == before
