"""Agent context check and read-list tool.

    python scripts/context/context.py check          # CI: budgets, context fields, links
    python scripts/context/context.py show TASK-3001  # a task's read list and sizes

`check` enforces:
- the reading budgets below (8, 12, 20 and 8 KB for tiers 0 to 3);
- a "Summary for agents" of 1 KB or less in design docs over 20 KB;
- `context:` on active `kind: code` tasks;
- that every `context:` entry and `interfaces:` team resolves, including anchors;
- that relative links in the agent-facing docs resolve, including anchors.

A budget overrun within the tolerance in budgets.json is a warning and doesn't fail the
check: PRs that each fit can add up to a small overrun on `main`, which shouldn't block
unrelated work. A larger overrun, or any other problem, fails.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("tasks", "teams"):
    sys.path.insert(0, str(ROOT / "scripts" / sub))

import boards  # noqa: E402
import taskfile  # noqa: E402
import teams as team_manifest  # noqa: E402

KB = 1024
TIER0_BUDGET = 8 * KB
TIER1_BUDGET = 12 * KB
TIER2_BUDGET = 20 * KB
TIER3_BUDGET = 8 * KB
LARGE_DESIGN = 20 * KB
SUMMARY_BUDGET = 1 * KB
BUDGETS_FILE = Path(__file__).with_name("budgets.json")
DEFAULT_TOLERANCE = 0.10
SUMMARY_HEADING = "Summary for agents"
ACTIVE = ("open", "claimed", "review", "stalled", "blocked")

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LINES = re.compile(r"^L(\d+)(?:-L(\d+))?$")
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Read:
    tier: int
    label: str
    size: int


class Overrun(str):
    """A budget overrun small enough to warn about instead of failing."""


def load_tolerance(path: Path = BUDGETS_FILE) -> float:
    """Allowed overrun as a fraction of a budget; the default if the file omits it."""
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    value = data.get("overrun_tolerance", DEFAULT_TOLERANCE)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < 1:
        raise ValueError(f"{path}: overrun_tolerance must be a number from 0 up to 1, not {value!r}")
    return float(value)


TOLERANCE = load_tolerance()


def over_budget(message: str, size: int, budget: int) -> list[str]:
    """Nothing within budget, an Overrun within the tolerance, else a plain error."""
    if size <= budget:
        return []
    return [Overrun(message) if size <= budget * (1 + TOLERANCE) else message]


def size_of(text: str) -> int:
    return len(text.encode("utf-8"))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def slug(text: str) -> str:
    """GitHub's heading anchor for the rendered heading text."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[`*]", "", text)
    text = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return text.replace(" ", "-")


def unfenced(text: str, inline: bool) -> list[str]:
    """Lines with fenced code blanked; with `inline`, inline code is removed too."""
    out, fenced = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            fenced = not fenced
            out.append("")
        elif fenced:
            out.append("")
        else:
            out.append(re.sub(r"`[^`]*`", "", line) if inline else line)
    return out


def headings(text: str) -> list[tuple[int, int, str]]:
    """(line index, level, anchor) per heading, with GitHub's -1, -2 suffixes."""
    seen: dict[str, int] = {}
    found = []
    for i, line in enumerate(unfenced(text, inline=False)):
        m = HEADING.match(line)
        if not m:
            continue
        base = slug(m.group(2))
        n = seen.get(base, 0)
        seen[base] = n + 1
        found.append((i, len(m.group(1)), base if n == 0 else f"{base}-{n}"))
    return found


def section(text: str, anchor: str) -> str | None:
    """The section with this anchor, up to the next heading at the same or a higher level."""
    lines = text.splitlines(keepends=True)
    found = headings(text)
    for k, (start, level, name) in enumerate(found):
        if name == anchor:
            end = next((i for i, lv, _ in found[k + 1:] if lv <= level), len(lines))
            return "".join(lines[start:end])
    return None


def resolve(entry: str, root: Path) -> tuple[int | None, str | None]:
    """Size of a `context:` entry (file, file.md#anchor or file#L10-L40), or an error."""
    rel, _, frag = entry.partition("#")
    path = root / rel
    if not rel or not path.is_file():
        hint = " (folders are not allowed)" if rel and path.is_dir() else ""
        return None, f"{entry}: no such file{hint}"
    text = read_text(path)
    if not frag:
        return size_of(text), None
    m = LINES.match(frag)
    if m:
        first, last = int(m.group(1)), int(m.group(2) or m.group(1))
        lines = text.splitlines(keepends=True)
        if not 1 <= first <= last <= len(lines):
            return None, f"{entry}: line range outside the file ({len(lines)} lines)"
        return size_of("".join(lines[first - 1:last])), None
    if path.suffix != ".md":
        return None, f"{entry}: use #L<first>-L<last> for non-markdown files"
    part = section(text, frag)
    if part is None:
        return None, f"{entry}: no heading with anchor #{frag}"
    return size_of(part), None


def list_field(task: taskfile.Task, key: str) -> list[str]:
    value = task.get(key).strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [v.strip() for v in value.split(",") if v.strip()]


def load_tasks(root: Path) -> list[taskfile.Task]:
    return [taskfile.read(p) for p in sorted((root / "docs/tasks").rglob("TASK-*.md"))]


def tier1_files(team: str, root: Path) -> list[Path]:
    base = root / "docs/teams" / team
    return [base / "README.md", base / "status.md", base / "open-questions.md",
            root / "docs/tasks" / team / "README.md"]


def rendered_boards(root: Path) -> dict[Path, str]:
    """Boards as they should read for the current headers, so a stale one can't hide an overrun."""
    try:
        files, _ = boards.expected(root)
    except OSError:
        return {}
    return files


def tier1_text(path: Path, views: dict[Path, str]) -> str | None:
    if path in views:
        return views[path]
    return read_text(path) if path.is_file() else None


def needs_context(task: taskfile.Task) -> bool:
    return task.get("kind") == "code" and task.get("status") in ACTIVE


def link_scope(root: Path) -> list[Path]:
    files = [root / "README.md", root / "AGENTS.md", root / "CLAUDE.md"]
    files += [root / "docs" / n for n in (
        "project.md", "Open-Questions.md", "Archived-Questions.md", "safety-requirements.md",
        "calibration.md", "test-plan.md")]
    files += sorted((root / "docs/skills").glob("*.md"))
    files += sorted((root / "docs/teams").rglob("*.md"))
    files += sorted((root / "docs/tasks").rglob("*.md"))
    return [f for f in files if f.is_file()]


def check_links(path: Path, root: Path, cache: dict[Path, set[str]], text: str | None = None) -> list[str]:
    errors = []
    name = path.relative_to(root).as_posix()
    for n, line in enumerate(unfenced(read_text(path) if text is None else text, inline=True), 1):
        for m in LINK.finditer(line):
            target = m.group(1).strip("<>")
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            file_part, _, frag = target.partition("#")
            dest = (path.parent / file_part).resolve() if file_part else path
            if not dest.exists():
                errors.append(f"{name}:{n}: broken link {target}")
                continue
            if frag and dest.is_file() and dest.suffix == ".md":
                if dest not in cache:
                    cache[dest] = {a for _, _, a in headings(read_text(dest))}
                if frag not in cache[dest]:
                    errors.append(f"{name}:{n}: no heading #{frag} in {target}")
    return errors


def check_teams(root: Path, teams: list) -> list[str]:
    errors = []
    core = size_of(read_text(root / "CLAUDE.md"))
    errors += over_budget(f"CLAUDE.md: {core} bytes, Tier 0 budget is {TIER0_BUDGET}", core, TIER0_BUDGET)
    views = rendered_boards(root)
    for team in teams:
        files = tier1_files(team.id, root)
        texts = {f: tier1_text(f, views) for f in files}
        missing = [f.relative_to(root).as_posix() for f, t in texts.items() if t is None]
        if missing:
            errors.append(f"{team.id}: missing Tier 1 files {', '.join(missing)}")
        else:
            total = sum(size_of(t) for t in texts.values())
            errors += over_budget(f"{team.id}: Tier 1 is {total} bytes, budget is {TIER1_BUDGET}",
                                  total, TIER1_BUDGET)
        iface = root / "docs/teams" / team.id / "interfaces.md"
        if not iface.is_file():
            errors.append(f"{team.id}: missing docs/teams/{team.id}/interfaces.md")
        else:
            size = size_of(read_text(iface))
            errors += over_budget(f"{team.id}: interfaces.md is {size} bytes, budget is {TIER3_BUDGET}",
                                  size, TIER3_BUDGET)
    for design in sorted((root / "docs/teams").glob("*/designs/*.md")):
        text = read_text(design)
        if size_of(text) <= LARGE_DESIGN:
            continue
        name = design.relative_to(root).as_posix()
        summary = section(text, slug(SUMMARY_HEADING))
        if summary is None:
            errors.append(f"{name}: over 20 KB, needs a '## {SUMMARY_HEADING}' section")
        else:
            size = size_of(summary)
            errors += over_budget(f"{name}: summary is {size} bytes, budget is {SUMMARY_BUDGET}",
                                  size, SUMMARY_BUDGET)
    return errors


def check_tasks(root: Path, team_ids: set[str]) -> list[str]:
    errors = []
    for task in load_tasks(root):
        name = task.path.relative_to(root).as_posix()
        context = list_field(task, "context")
        if needs_context(task) and not context:
            errors.append(f"{name}: kind: code task needs a context: list")
        for team in list_field(task, "interfaces"):
            if team not in team_ids:
                errors.append(f"{name}: interfaces: unknown team '{team}'")
        if task.get("status") not in ACTIVE:
            continue
        total = size_of(read_text(task.path))
        for entry in context:
            size, error = resolve(entry, root)
            if error:
                errors.append(f"{name}: context: {error}")
            else:
                total += size
        errors += over_budget(f"{name}: Tier 2 is {total} bytes, budget is {TIER2_BUDGET}; "
                              "point context: at sections or line ranges", total, TIER2_BUDGET)
    return errors


def check(root: Path) -> list[str]:
    """Every problem found; those that are Overrun are warnings."""
    teams = team_manifest.load(root / "docs/teams/teams.yml")
    errors = check_teams(root, teams)
    errors += check_tasks(root, {t.id for t in teams})
    cache: dict[Path, set[str]] = {}
    views = rendered_boards(root)
    for path in link_scope(root):
        errors += check_links(path, root, cache, views.get(path))
    return errors


def find_task(task_id: str, root: Path) -> taskfile.Task | None:
    task_id = task_id.upper()
    if not task_id.startswith("TASK-"):
        task_id = f"TASK-{task_id}"
    return next((t for t in load_tasks(root) if t.id == task_id), None)


def reads_for(task: taskfile.Task, root: Path) -> tuple[list[Read], list[str]]:
    reads, errors = [Read(0, "CLAUDE.md", size_of(read_text(root / "CLAUDE.md")))], []
    views = rendered_boards(root)
    for f in tier1_files(task.get("team"), root):
        text = tier1_text(f, views)
        if text is not None:
            reads.append(Read(1, f.relative_to(root).as_posix(), size_of(text)))
    reads.append(Read(2, task.path.relative_to(root).as_posix(), size_of(read_text(task.path))))
    for entry in list_field(task, "context"):
        size, error = resolve(entry, root)
        if error:
            errors.append(error)
        else:
            reads.append(Read(2, entry, size))
    for team in list_field(task, "interfaces"):
        iface = root / "docs/teams" / team / "interfaces.md"
        if iface.is_file():
            reads.append(Read(3, iface.relative_to(root).as_posix(), size_of(read_text(iface))))
        else:
            errors.append(f"interfaces: no docs/teams/{team}/interfaces.md")
    return reads, errors


def show(task_id: str, root: Path) -> int:
    task = find_task(task_id, root)
    if task is None:
        print(f"no task {task_id}", file=sys.stderr)
        return 1
    reads, errors = reads_for(task, root)
    budgets = {0: TIER0_BUDGET, 1: TIER1_BUDGET, 2: TIER2_BUDGET, 3: TIER3_BUDGET}
    print(f"{task.id}: {task.get('title')}")
    for tier in (0, 1, 2, 3):
        rows = [r for r in reads if r.tier == tier]
        if not rows:
            continue
        total = sum(r.size for r in rows)
        each = " each" if tier == 3 else ""
        print(f"\nTier {tier}: {total / KB:.1f} KB (budget {budgets[tier] // KB} KB{each})")
        for r in rows:
            print(f"  {r.size / KB:6.1f} KB  {r.label}")
    print(f"\nTotal: {sum(r.size for r in reads) / KB:.1f} KB")
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agent context check and read list.")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="check budgets, context fields and links")
    s = sub.add_parser("show", help="list a task's reads and their sizes")
    s.add_argument("task", help="for example TASK-3001 or 3001")
    args = parser.parse_args(argv)
    if args.command == "show":
        return show(args.task, args.root)
    found = check(args.root)
    warnings = [f for f in found if isinstance(f, Overrun)]
    errors = [f for f in found if not isinstance(f, Overrun)]
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(error)
    if warnings:
        print(f"\n{len(warnings)} small context overrun(s), within {TOLERANCE:.0%}: not failing. "
              "Trim any your change caused.")
    if errors:
        print(f"\n{len(errors)} context problem(s). See docs/tasks/README.md, 'Context fields'.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
