"""Create the task system in a project from a file of setup answers.

    python setup/new_project.py --answers answers.json --target ../my-project --dry-run
    python setup/new_project.py --answers answers.json --target ../my-project
    python setup/new_project.py --add dispatcher --target ../my-project

The first two set a project up. Existing files are never changed; they are listed as skipped.

--add gives a project an optional part it was set up without. It creates the part's files and merges
its lines into the shared ones, keeping the project's own edits. A file it can't merge is left alone
and the change is printed.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
TEXT = ("project", "purpose", "repository", "base_branch", "owner", "approver",
        "claim_mode", "agents_may_merge", "time_zone")
SAVED = "scripts/setup.json"
# How the boards reach the base branch. The first is used when the answers don't say.
BOARD_UPDATES = ("Pull request", "Direct commit")
# Optional parts: the name people see, whether setup includes it by default, and the files only it needs.
# Shared template files mark its lines with {{#part}}...{{/part}}, or {{^part}}...{{/part}} for without.
PARTS = {
    "test_cycle": ("Test Cycle", True, ("docs/skills/test-cycle.md",)),
    "research_cycle": ("Research Cycle", True, ("docs/skills/research-cycle.md", "docs/research/README.md")),
    "bench_tests": ("Bench tests", False, ("docs/skills/bench-test.md", "tests/bench/README.md")),
    "dispatcher": ("Dispatcher", False, ("docs/skills/automation-dispatcher.md", "docs/skills/automations.md")),
}
PART_OF = {path: part for part, (_, _, paths) in PARTS.items() for path in paths}
TEAM_ID = re.compile(r"[a-z][a-z0-9-]*")
# Short enough to scan in a list, and plain enough to name a folder.
LABEL = re.compile(r"(?=.{1,16}\Z)[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*")


def problems(answers: dict) -> list[str]:
    found = [f"{key}: needs a value" for key in TEXT if not str(answers.get(key) or "").strip()]
    found += [f"{key}: must be one line without quotes, backslashes or |" for key in TEXT
              if re.search(r'[\n"\\|]', str(answers.get(key) or ""))]
    for check in answers.get("checks", []):
        if not (check.get("name") and check.get("command")):
            found.append("checks: each one needs a name and a command")
    if answers.get("board_updates", BOARD_UPDATES[0]) not in BOARD_UPDATES:
        found.append(f"board_updates: must be {' or '.join(map(repr, BOARD_UPDATES))}")
    # Optional, because projects set up before labels existed use their full name.
    if "label" in answers and not (isinstance(answers["label"], str) and LABEL.fullmatch(answers["label"])):
        found.append("label: must be 1 to 16 letters and digits, with single spaces or hyphens between them")
    chosen = answers.get("parts", {})
    if not isinstance(chosen, dict) or not all(isinstance(on, bool) for on in chosen.values()):
        found.append("parts: each one must be true or false")
    elif set(chosen) - set(PARTS):
        found.append(f"parts: must be among {', '.join(PARTS)}")
    teams = answers.get("teams") or []
    if not teams:
        found.append("teams: needs at least one team")
    names: dict[str, str] = {}
    blocks = []
    for team in teams:
        id = team.get("id", "")
        if not TEAM_ID.fullmatch(id):
            found.append(f"team {id!r}: the id must be lowercase letters, digits and hyphens")
        if not (team.get("name") and team.get("mission")):
            found.append(f"team {id!r}: needs a name and a mission")
        for name in {n.lower() for n in (id, team.get("name", ""), *team.get("aliases", []))}:
            if names.setdefault(name, id) != id:
                found.append(f"team {id!r}: {name!r} is already used by {names[name]!r}")
        for path in team.get("paths", []):
            if path.startswith(("/", "\\")) or ".." in Path(path).parts or ":" in path or "\\" in path:
                found.append(f"team {id!r}: {path!r} must be a relative path with forward slashes")
        block = team.get("id_block") or []
        if len(block) != 2 or not all(isinstance(n, int) for n in block) or not 0 < block[0] <= block[1]:
            found.append(f"team {id!r}: id_block must be [first, last]")
        else:
            blocks.append((*block, id))
    if len({t.get("id") for t in teams}) != len(teams):
        found.append("teams: two teams have the same id")
    blocks.sort()
    for (_, last, a), (first, _, b) in zip(blocks, blocks[1:]):
        if first <= last:
            found.append(f"teams {a!r} and {b!r}: id ranges overlap")
    if teams and not any("*" in t.get("paths", []) for t in teams):
        found.append('teams: give one team the path "*" so every file has an owner')
    return found


def parts(answers: dict) -> dict[str, bool]:
    return {part: answers.get("parts", {}).get(part, default) for part, (_, default, _) in PARTS.items()}


def choose(text: str, chosen: dict[str, bool]) -> str:
    """Keep or drop the text marked for each optional part. A marker alone on a line takes the line with it."""
    for part, on in chosen.items():
        for mark, keep in (("#", on), ("^", not on)):
            text = re.sub(rf"(?ms)^\{{\{{\{mark}{part}\}}\}}\n(.*?)^\{{\{{/{part}\}}\}}\n", r"\1" if keep else "", text)
            text = re.sub(rf"\{{\{{\{mark}{part}\}}\}}(.*?)\{{\{{/{part}\}}\}}", r"\1" if keep else "", text)
    return text


def bullets(items: list[str], empty: str) -> str:
    return "\n".join(f"- {item}" for item in items) or empty


def team_files(team: dict) -> dict[str, str]:
    id, name, mission = team["id"], team["name"], team["mission"].rstrip(".")
    first, last = team["id_block"]
    base = f"docs/teams/{id}/"
    aliases = ", ".join(team.get("aliases", [])) or "none"
    owned = bullets([f"`{p}`" for p in team.get("paths", [])], "None beyond its own documents.")
    return {
        base + "README.md": f"""# {name} (`{id}`)

Listed in [`teams.yml`](../teams.yml), which wins if this page differs.

## Mission

{mission}.

## Owned paths

{owned}

A longer path owned by another team wins, and `*` means everything no other team owns. Changes
outside these paths go in the task's `touches:`.

## Key files

- None listed yet.

## Rules

- None beyond [CLAUDE.md](../../../CLAUDE.md) yet.

## Tasks

[Board](../../tasks/{id}/README.md). New task ids: {first} to {last}. Other names: {aliases}.
""",
        base + "status.md": f"""# {name}: status

Keep this short: focus, gaps and decisions in force.

## Now

- Nothing started.

## Known gaps

- None recorded.

## Decisions in force

- None yet.
""",
        base + "open-questions.md": f"""# {name}: open questions

Rules: [open-questions](../../skills/open-questions.md).

None.
""",
        base + "interfaces.md": f"""# {name}: interfaces

What other teams may rely on. Change an entry only with its documentation and tests.

Nothing is defined yet.
""",
    }


def manifest(teams: list[dict]) -> str:
    # JSON strings and lists are valid YAML, so names with punctuation stay intact.
    lines = ["# Teams: ids, owned paths, other names and task id ranges.",
             '# A trailing "/" means everything under a folder, "*" means everything else, and the',
             "# longest match wins. Every team also owns docs/teams/<id>/ and docs/tasks/<id>/.",
             "", "teams:"]
    for team in teams:
        lines += [f"  - id: {team['id']}",
                  f"    name: {json.dumps(team['name'], ensure_ascii=False)}",
                  f"    mission: {json.dumps(team['mission'], ensure_ascii=False)}",
                  f"    aliases: {json.dumps(team.get('aliases', []), ensure_ascii=False)}",
                  f"    id_block: {json.dumps(team['id_block'])}",
                  f"    paths: {json.dumps(team.get('paths', []), ensure_ascii=False)}"]
    return "\n".join(lines) + "\n"


def teams_page(teams: list[dict]) -> str:
    rows = "\n".join(f"| [{t['name']}]({t['id']}/README.md) | `{t['id']}` | {t['mission']} "
                     f"| {t['id_block'][0]}-{t['id_block'][1]} |" for t in teams)
    return f"""# Teams

[`teams.yml`](teams.yml) is the source for ids, owned paths, other names and task id ranges.

| Team | id | Covers | Task ids |
| --- | --- | --- | --- |
{rows}

- **Files** belong to the team with the most specific matching path.
- **Tasks** belong to the team that owns most of what they change. Other teams' paths go in
  `touches:`.
- **Shared contracts** have one owner. Other teams propose changes through a task for that team.
- **Questions** go to the team's `open-questions.md`; cross-team ones to
  [Open-Questions.md](../Open-Questions.md).

Each team's folder holds its charter (`README.md`), `status.md`, `open-questions.md`,
`interfaces.md` and, when needed, `designs/`.
"""


def planned(answers: dict) -> dict[str, str]:
    """Every file to create, by path relative to the project."""
    values = {key: str(answers[key]).strip() for key in TEXT}
    values["purpose"] = values["purpose"].rstrip(".")
    values["stalled_hours"] = str(answers.get("stalled_hours", 24))
    values["label"] = answers.get("label", values["project"])
    values["slug"] = re.sub(r"[^a-z0-9]+", "-", values["label"].lower()).strip("-") or "project"
    values["board_updates"] = answers.get("board_updates", BOARD_UPDATES[0])
    repository = values["repository"]
    values["repository_url"] = repository if "://" in repository else f"https://github.com/{repository}"
    chosen = parts(answers)
    values["parts"] = ", ".join(PARTS[part][0] for part, on in chosen.items() if on) or "None"
    values["conventions"] = bullets(answers.get("conventions", []), "- None recorded yet.")
    files = {}
    for path in sorted(TEMPLATE.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            name = path.relative_to(TEMPLATE).as_posix()
            if not chosen.get(PART_OF.get(name), True):
                continue
            text = choose(path.read_text(encoding="utf-8"), chosen)
            text = re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)
            files[name] = text
    files["scripts/checks.json"] = json.dumps(answers.get("checks", []), indent=2, ensure_ascii=False) + "\n"
    files[SAVED] = json.dumps({**answers, "parts": chosen}, indent=2, ensure_ascii=False) + "\n"
    files["docs/teams/teams.yml"] = manifest(answers["teams"])
    files["docs/teams/README.md"] = teams_page(answers["teams"])
    for team in answers["teams"]:
        files.update(team_files(team))
        for path in team.get("paths", []):
            if path.endswith("/"):
                files[path + ".gitkeep"] = ""
    return files


def write(path: Path, text: str, newline: str = "\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=newline) as f:
        f.write(text)


def update_boards(target: Path) -> int:
    return subprocess.run([sys.executable, "scripts/tasks/boards.py"], cwd=target).returncode


def report(verb: str, names: list[str], dry_run: bool) -> None:
    if names:
        print(f"{'Would ' + verb.lower() if dry_run else verb + 'd'} {len(names)} files:")
        print("\n".join(f"  {name}" for name in names))


def create(answers: dict, target: Path, dry_run: bool) -> int:
    created, skipped = [], []
    for name, text in planned(answers).items():
        path = target / name
        if name.endswith("/.gitkeep") and path.parent.is_dir() and any(path.parent.iterdir()):
            continue
        if path.exists():
            skipped.append(name)
            continue
        created.append(name)
        if not dry_run:
            write(path, text)
    report("Create", created, dry_run)
    if skipped:
        print(f"Skipped {len(skipped)} files that already exist:")
        print("\n".join(f"  {name}" for name in skipped))
    if not dry_run and "docs/tasks/README.md" in created:
        return update_boards(target)
    return 0


def merge(current: str, before: str, after: str) -> str | None:
    """The change from before to after, applied to current. None if it conflicts with the project's edits."""
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder) / name for name in ("current", "before", "after")]
        for path, text in zip(paths, (current, before, after)):
            write(path, text)
        result = subprocess.run(["git", "merge-file", "-p", *map(str, paths)], capture_output=True)
    return result.stdout.decode("utf-8") if result.returncode == 0 else None


def add_parts(answers: dict, names: list[str], target: Path, dry_run: bool) -> int:
    before = planned(answers)
    after = planned({**answers, "parts": {**parts(answers), **dict.fromkeys(names, True)}})
    created, changed, by_hand = {}, {}, {}
    for name, text in after.items():
        if text == before.get(name):
            continue
        path = target / name
        if not path.exists() and name not in before:
            created[name] = text
            continue
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        # A file the project removed, or made itself under a new part's name, is a person's call.
        merged = merge(current, before[name], text) if current is not None and name in before else None
        if merged is None:
            by_hand[name] = "".join(difflib.unified_diff(
                before.get(name, "").splitlines(True), text.splitlines(True), f"a/{name}", f"b/{name}"))
        else:
            changed[name] = merged
    if not dry_run:
        for name, text in created.items():
            write(target / name, text)
        for name, text in changed.items():
            write(target / name, text, "\r\n" if b"\r\n" in (target / name).read_bytes() else "\n")
    report("Create", list(created), dry_run)
    report("Update", list(changed), dry_run)
    if by_hand:
        print(f"{len(by_hand)} files need this change made by hand:\n")
        print("\n".join(by_hand.values()))
    # The project's boards are left alone: the next board update rebuilds them.
    return 1 if by_hand else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--answers", type=Path, help="JSON file; see answers.example.json")
    source.add_argument("--add", choices=PARTS, action="append", metavar="PART",
                        help=f"add an optional part to a project already set up: {', '.join(PARTS)}")
    parser.add_argument("--target", type=Path, required=True, help="the project's root folder, a Git repository")
    parser.add_argument("--dry-run", action="store_true", help="list the files and write nothing")
    args = parser.parse_args(argv)
    if not (args.target / ".git").exists():
        print(f"{args.target}: not the root of a Git repository; run git init first", file=sys.stderr)
        return 1
    saved = args.target / SAVED
    if args.add and not saved.is_file():
        print(f"{saved}: not found, so this project wasn't set up by this version of the kit", file=sys.stderr)
        return 1
    answers = json.loads((saved if args.add else args.answers).read_text(encoding="utf-8"))
    errors = problems(answers)
    if not errors and args.add:
        errors = [f"{part}: this project already has it" for part in args.add if parts(answers)[part]]
    elif not errors and saved.is_file():
        earlier = json.loads(saved.read_text(encoding="utf-8"))
        if parts(earlier) != parts(answers):
            errors = ["parts: this project is already set up with other parts; use --add to add one"]
        if earlier.get("label") != answers.get("label"):
            errors.append(f"label: this project is already set up with {earlier.get('label') or 'no label'}; keep that")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if args.add:
        return add_parts(answers, args.add, args.target, args.dry_run)
    return create(answers, args.target, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
