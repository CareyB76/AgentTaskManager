"""Set up projects from the example answers and run their own checks."""

import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT / "setup"), str(KIT / "tools")]

import new_project  # noqa: E402
import package  # noqa: E402

ANSWERS = json.loads((KIT / "setup/answers.example.json").read_text(encoding="utf-8"))
PARTS = list(new_project.PARTS)
# Words that only make sense in a project with the part.
WORDS = {
    "test_cycle": r"test[- ]cycle",
    "research_cycle": r"research|verdict",
    "bench_tests": r"\bbench",
    "dispatcher": r"dispatch|automation",
}


def run(*args):
    return subprocess.run([sys.executable, str(KIT / "setup/new_project.py"), *map(str, args)],
                          capture_output=True, text=True)


def setup_project(target, *extra, parts=None):
    answers = target.parent / f"{target.name}-answers.json"
    answers.write_text(json.dumps({**ANSWERS, "parts": parts or {}}), encoding="utf-8")
    return run("--answers", answers, "--target", target, *extra)


def only(*names):
    return {part: part in names for part in PARTS}


def files(root):
    return {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8") for path in root.rglob("*")
            if path.is_file() and not {".git", "__pycache__", ".pytest_cache"} & set(path.relative_to(root).parts)}


def check(repo):
    # Stand in for the example project's own code, which its example check command tests.
    test = repo / "tests/dashboard/test_example.py"
    test.parent.mkdir(parents=True, exist_ok=True)
    test.write_text("def test_example():\n    pass\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    result = subprocess.run([sys.executable, "scripts/check.py"], cwd=repo, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def commit(repo):
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Change"], cwd=repo, check=True)


def new_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return path


@pytest.fixture
def repo(tmp_path):
    return new_repo(tmp_path / "project")


@pytest.mark.parametrize("parts", [only(), only(*PARTS)], ids=["no parts", "all parts"])
def test_new_project_passes_its_own_checks(repo, parts):
    result = setup_project(repo, parts=parts)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "no commit yet" in check(repo)  # setup is checked before the first commit
    commit(repo)
    assert "no commit yet" not in check(repo)


@pytest.mark.parametrize("chosen", [c for n in range(len(PARTS) + 1) for c in itertools.combinations(PARTS, n)],
                         ids=lambda c: "+".join(c) or "none")
def test_a_skipped_part_leaves_nothing_behind(repo, chosen):
    assert setup_project(repo, parts=only(*chosen)).returncode == 0
    for script in (["scripts/tasks/boards.py", "--check"], ["scripts/context/context.py", "check"]):
        result = subprocess.run([sys.executable, *script], cwd=repo, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
    found = files(repo)
    for name, text in found.items():
        assert not re.search(r"\{\{[#^/]", text), name
    documents = {name: text for name, text in found.items() if name.endswith(".md")}
    for part, words in WORDS.items():
        using = [name for name, text in documents.items() if re.search(words, name + text, re.IGNORECASE)]
        assert bool(using) == (part in chosen), (part, using)


def test_the_defaults_match_the_example():
    assert new_project.parts({}) == ANSWERS["parts"]


@pytest.mark.parametrize("part", PARTS)
def test_adding_a_part_gives_the_same_project_as_choosing_it(repo, tmp_path, part):
    rest = [p for p in PARTS if p != part]
    assert setup_project(repo, parts=only(*rest)).returncode == 0
    result = run("--add", part, "--target", repo)
    assert result.returncode == 0, result.stdout + result.stderr
    # The next board update does this.
    subprocess.run([sys.executable, "scripts/tasks/boards.py"], cwd=repo, check=True, capture_output=True)
    whole = new_repo(tmp_path / "whole")
    assert setup_project(whole, parts=only(*PARTS)).returncode == 0
    assert files(repo) == files(whole)
    check(repo)


def test_adding_a_part_keeps_the_projects_edits(repo):
    assert setup_project(repo, parts=only()).returncode == 0
    rules = repo / "CLAUDE.md"
    text = rules.read_text(encoding="utf-8") + "\n- Our own rule.\n"
    rules.write_bytes(text.replace("\n", "\r\n").encode())
    before = files(repo)
    assert run("--add", "test_cycle", "--target", repo, "--dry-run").returncode == 0
    assert files(repo) == before
    assert run("--add", "test_cycle", "--target", repo).returncode == 0
    data = rules.read_bytes()
    assert b"Our own rule." in data and b"Run a Test Cycle" in data
    assert data.count(b"\n") == data.count(b"\r\n")  # line endings are kept too


def test_adding_a_part_leaves_conflicts_to_a_person(repo):
    assert setup_project(repo, parts=only()).returncode == 0
    settings = repo / "docs/project.md"
    ours = settings.read_text(encoding="utf-8").replace("| Optional parts | None |", "| Optional parts | ours |")
    settings.write_text(ours, encoding="utf-8")
    (repo / "docs/skills/test-cycle.md").write_text("ours\n", encoding="utf-8")
    result = run("--add", "test_cycle", "--target", repo)
    assert result.returncode == 1
    assert "2 files need this change made by hand" in result.stdout
    assert "+| Optional parts | Test Cycle |" in result.stdout
    assert settings.read_text(encoding="utf-8") == ours
    assert (repo / "docs/skills/test-cycle.md").read_text(encoding="utf-8") == "ours\n"
    assert "Run a Test Cycle" in (repo / "CLAUDE.md").read_text(encoding="utf-8")


def test_wrong_part_requests_are_refused(repo):
    assert "wasn't set up" in run("--add", "test_cycle", "--target", repo).stderr
    assert "must be among" in setup_project(repo, parts={"tests": True}).stderr
    assert "true or false" in setup_project(repo, parts={"dispatcher": "no"}).stderr
    assert setup_project(repo).returncode == 0
    assert "already has it" in run("--add", "test_cycle", "--target", repo).stderr
    assert "use --add" in setup_project(repo, parts=only(*PARTS)).stderr


def test_board_updates_use_a_pull_request_unless_the_answers_say_otherwise(repo, tmp_path):
    def setting(answers):
        return re.search(r"\| Board updates \| (.*) \|", new_project.planned(answers)["docs/project.md"])[1]

    old = {key: value for key, value in ANSWERS.items() if key != "board_updates"}  # answers saved by 2.0
    assert not new_project.problems(old) and setting(old) == "Pull request"
    assert setting({**ANSWERS, "board_updates": "Direct commit"}) == "Direct commit"
    assert any("board_updates" in p for p in new_project.problems({**ANSWERS, "board_updates": "direct"}))


def test_the_label_names_everything_the_dispatcher_uses():
    whole = {**ANSWERS, "parts": only(*PARTS)}
    made = new_project.planned(whole)
    registry = made["docs/skills/automations.md"]
    names = re.findall(r"(?m)^\| (.+?) \|.*\]\(", registry)
    assert len(names) == 10 and all(name.startswith("GS ") for name in names)
    dispatcher = made["docs/skills/automation-dispatcher.md"]
    for text in ("TEMP GS Fast", "TEMP GS Slow", '"GS Dispatcher"', "Start the GS dispatcher"):
        assert text in registry
    assert "**GS Dispatcher**" in dispatcher and "Start the GS dispatcher" in made["CLAUDE.md"]
    assert set(re.findall(r"%LOCALAPPDATA%\\([^\\]+)", registry + dispatcher)) == {"gs"}
    # The full name is left only where it means the workspace.
    assert re.findall(r".*Garden Sensors.*", registry + dispatcher) == [
        line for line in registry.splitlines() if line.strip().startswith("`Garden Sensors`, worktree")]


def test_a_project_without_a_label_keeps_its_names(repo):
    old = {key: value for key, value in ANSWERS.items() if key != "label"}
    assert not new_project.problems(old)
    registry = new_project.planned({**old, "parts": only(*PARTS)})["docs/skills/automations.md"]
    assert "| Garden Sensors Dev Cycle |" in registry and "TEMP Garden Sensors Fast" in registry
    assert "%LOCALAPPDATA%\\garden-sensors\\automation-status" in registry
    # Running setup again can't mix two sets of names.
    answers = repo.parent / "old.json"
    answers.write_text(json.dumps(old), encoding="utf-8")
    assert run("--answers", answers, "--target", repo).returncode == 0
    assert "set up with no label" in setup_project(repo, parts=ANSWERS["parts"]).stderr
    assert run("--answers", answers, "--target", repo).returncode == 0


@pytest.mark.parametrize("label, valid", [
    ("GS", True), ("Garden-2 S", True), ("x" * 16, True), ("x" * 17, False), ("", False), (None, False),
    ("G/S", False), ("..", False), (" GS", False), ("GS\n", False), ("G  S", False), ("Gärten", False)])
def test_a_label_is_short_and_safe_for_a_folder(label, valid):
    assert any(p.startswith("label") for p in new_project.problems({**ANSWERS, "label": label})) != valid


def test_every_placeholder_is_filled_in(repo):
    assert setup_project(repo).returncode == 0
    left = {(path, name) for path, text in files(repo).items() for name in re.findall(r"\{\{(\w+)\}\}", text)}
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


def test_links_in_the_kits_documents_work_in_the_package():
    broken = []
    for page in [KIT / "README.md", KIT / "INSTALL.md", *(KIT / "docs").glob("*.md")]:
        for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"(?ms)^ *```.*?^ *```", "", page.read_text(encoding="utf-8"))):
            if "://" in target:
                continue
            path, _, heading = target.partition("#")
            file = (page.parent / path).resolve() if path else page
            if not file.exists() or file.relative_to(KIT).parts[0] not in package.CONTENTS:
                broken.append((page.name, target))
            elif heading:
                titles = re.findall(r"(?m)^#+ (.+)$", file.read_text(encoding="utf-8"))
                if heading not in {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}:
                    broken.append((page.name, target))
    assert not broken


def test_the_guide_lists_every_skill():
    guide = (KIT / "docs/skills.md").read_text(encoding="utf-8")
    # automations.md is the dispatcher's list of jobs, not a skill to ask for.
    skills = {path.stem for path in (KIT / "template/docs/skills").glob("*.md")} - {"automations"}
    assert not [name for name in sorted(skills) if f"/{name}.md)" not in guide]
