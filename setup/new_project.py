"""Create the task system in a project from a file of setup answers.

    python setup/new_project.py --answers answers.json --target ../my-project --dry-run
    python setup/new_project.py --answers answers.json --target ../my-project

Existing files are never changed; they are listed as skipped.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
TEXT = ("project", "purpose", "repository", "base_branch", "owner", "approver",
        "claim_mode", "agents_may_merge", "time_zone")
TEAM_ID = re.compile(r"[a-z][a-z0-9-]*")


def problems(answers: dict) -> list[str]:
    found = [f"{key}: needs a value" for key in TEXT if not str(answers.get(key) or "").strip()]
    found += [f"{key}: must be one line without quotes, backslashes or |" for key in TEXT
              if re.search(r'[\n"\\|]', str(answers.get(key) or ""))]
    for check in answers.get("checks", []):
        if not (check.get("name") and check.get("command")):
            found.append("checks: each one needs a name and a command")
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
    values["slug"] = re.sub(r"[^a-z0-9]+", "-", values["project"].lower()).strip("-") or "project"
    repository = values["repository"]
    values["repository_url"] = repository if "://" in repository else f"https://github.com/{repository}"
    values["conventions"] = bullets(answers.get("conventions", []), "- None recorded yet.")
    files = {}
    for path in sorted(TEMPLATE.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)
            files[path.relative_to(TEMPLATE).as_posix()] = text
    files["scripts/checks.json"] = json.dumps(answers.get("checks", []), indent=2, ensure_ascii=False) + "\n"
    files["docs/teams/teams.yml"] = manifest(answers["teams"])
    files["docs/teams/README.md"] = teams_page(answers["teams"])
    for team in answers["teams"]:
        files.update(team_files(team))
        for path in team.get("paths", []):
            if path.endswith("/"):
                files[path + ".gitkeep"] = ""
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--answers", type=Path, required=True, help="JSON file; see answers.example.json")
    parser.add_argument("--target", type=Path, required=True, help="the project's root folder, a Git repository")
    parser.add_argument("--dry-run", action="store_true", help="list the files and write nothing")
    args = parser.parse_args(argv)
    answers = json.loads(args.answers.read_text(encoding="utf-8"))
    errors = problems(answers)
    if not (args.target / ".git").exists():
        errors.append(f"{args.target}: not the root of a Git repository; run git init first")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    created, skipped = [], []
    for name, text in planned(answers).items():
        path = args.target / name
        if name.endswith("/.gitkeep") and path.parent.is_dir() and any(path.parent.iterdir()):
            continue
        if path.exists():
            skipped.append(name)
            continue
        created.append(name)
        if not args.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    print(f"{'Would create' if args.dry_run else 'Created'} {len(created)} files:")
    print("\n".join(f"  {name}" for name in created))
    if skipped:
        print(f"Skipped {len(skipped)} files that already exist:")
        print("\n".join(f"  {name}" for name in skipped))
    if not args.dry_run and "docs/tasks/README.md" in created:
        return subprocess.run([sys.executable, "scripts/tasks/boards.py"], cwd=args.target).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
