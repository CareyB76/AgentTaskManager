"""Render unfinished task dependencies from a committed Git snapshot as offline HTML."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from graphlib import CycleError, TopologicalSorter
from html import escape
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
from urllib.parse import quote

from taskfile import NAME, STATUSES, Task, parse_header

ROOT = Path(__file__).resolve().parents[2]
REPO_URL = "{{repository_url}}"
DEPENDS = re.compile(r"\[\s*(?:TASK-\d+(?:\s*,\s*TASK-\d+)*\s*)?\]")


def read_snapshot(root: Path, ref: str) -> tuple[str, str, list[Task]]:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=root)

    rev = git("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").decode().strip()
    date = git("show", "-s", "--format=%cs", rev).decode().strip()
    tasks = []
    with tarfile.open(fileobj=BytesIO(git("archive", rev, "docs/tasks"))) as archive:
        for entry in archive:
            path = PurePosixPath(entry.name)
            if entry.isfile() and path.name.startswith("TASK-") and path.suffix == ".md":
                with archive.extractfile(entry) as source:
                    tasks.append(Task(Path(path), parse_header(source.read().decode("utf-8-sig"))))
    return rev, date, tasks


def task_number(key: str) -> int:
    return int(key.removeprefix("TASK-"))


def dependencies(tasks: list[Task]) -> tuple[dict[str, Task], dict[str, set[str]]]:
    if not tasks:
        raise ValueError("the snapshot contains no task files")
    by_id = {}
    for task in tasks:
        path = task.path
        match = NAME.fullmatch(path.name)
        if not match or task.id != f"TASK-{match[1]}":
            raise ValueError(f"{path}: file name does not match id {task.id!r}")
        if task.id in by_id:
            raise ValueError(f"{path}: duplicate task {task.id}")
        status = task.get("status")
        if status not in STATUSES or (status == "done") != (path.parent.name == "done"):
            raise ValueError(f"{path}: invalid status or done/ placement ({status!r})")
        if not DEPENDS.fullmatch(task.get("depends_on")):
            raise ValueError(f"{path}: depends_on must be an inline list of TASK-<n> IDs")
        by_id[task.id] = task
    active = {key: task for key, task in by_id.items() if task.get("status") != "done"}
    for task in active.values():
        missing = set(task.depends_on()) - by_id.keys()
        if missing:
            raise ValueError(f"{task.path}: unknown prerequisite(s): {', '.join(sorted(missing))}")
    return active, {key: set(task.depends_on()) & active.keys() for key, task in active.items()}


def components(needs: dict[str, set[str]], unlocks: dict[str, set[str]]) -> list[set[str]]:
    remaining = set(needs)
    groups = []
    while remaining:
        group, pending = set(), [min(remaining, key=task_number)]
        while pending:
            key = pending.pop()
            if key not in group:
                group.add(key)
                pending.extend(needs[key] | unlocks[key])
        remaining -= group
        groups.append(group)
    return sorted(groups, key=lambda group: (-len(group), min(map(task_number, group))))


def diagram(group, index, tasks, needs, depth):
    keys = sorted(group, key=task_number)
    layers = [[] for _ in range(max(depth[key] for key in group) + 1)]
    for key in keys:
        layers[depth[key]].append(key)
    routes = {}
    earlier, later = defaultdict(list), defaultdict(list)
    # Give long arrows their own slots at intervening levels so they bypass boxes.
    for end in keys:
        for start in sorted(needs[end], key=task_number):
            route = [start]
            for level in range(depth[start] + 1, depth[end]):
                slot = (start, end, level)
                layers[level].append(slot)
                route.append(slot)
            route.append(end)
            routes[start, end] = route
            for a, b in zip(route, route[1:]):
                earlier[b].append(a)
                later[a].append(b)
    for _ in range(6):
        for direction, neighbors in ((layers, earlier), (layers[::-1], later)):
            positions = {key: i for layer in layers for i, key in enumerate(layer)}
            for layer in direction:
                layer.sort(key=lambda key: (
                    sum(positions[n] for n in neighbors[key]) / len(neighbors[key])
                    if neighbors[key] else positions[key]
                ))
                positions.update({key: i for i, key in enumerate(layer)})

    coordinates = {}
    box, step, height = 110, 150, 0
    for level, layer in enumerate(layers):
        y = 16
        for key in layer:
            real = isinstance(key, str)
            coordinates[key] = (16 + step * level + box // 2, y + (19 if real else 4))
            y += 49 if real else 10
        height = max(height, y + 6)
    width = 32 + step * (len(layers) - 1) + box
    yield f'<svg role="group" aria-label="Dependency cluster {index}" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
    yield (f'<defs><marker id="arrow-{index}" markerWidth="8" markerHeight="8" refX="7" refY="4" '
           'orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L8 4 L0 8 Z" fill="#54677b"/></marker></defs>')
    for (start, end), route in routes.items():
        points = [coordinates[key] for key in route]
        points[0] = (points[0][0] + box // 2, points[0][1])
        points[-1] = (points[-1][0] - box // 2 - 2, points[-1][1])
        path = f"M{points[0][0]} {points[0][1]}"
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            mid = (x1 + x2) // 2
            path += f" C{mid} {y1} {mid} {y2} {x2} {y2}"
        yield (f'<path class="edge" data-from="{start}" data-to="{end}" d="{path}" '
               f'marker-end="url(#arrow-{index})"><title>{start} is a prerequisite of {end}</title></path>')
    for key in keys:
        x, y = coordinates[key]
        task = tasks[key]
        status = task.get("status")
        label = escape(f"{key}: {task.get('title')} ({task.get('team')}, {status})")
        yield (f'<a class="node {status}" href="#{key}" aria-label="{label}"><title>{label}</title>'
               f'<rect x="{x - box // 2}" y="{y - 19}" width="{box}" height="38" rx="6"/>'
               f'<text x="{x}" y="{y - 2}">{key}</text><text class="state" x="{x}" y="{y + 12}">{status}</text></a>')
    yield "</svg>"


PAGE_START = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{project}} | Open work dependency graph</title>
<style>
body{background:#f5f7fb;color:#18263a;font:16px/1.5 system-ui,sans-serif;margin:0}
main{max-width:1250px;margin:auto;padding:1.5rem}
h1,h2,h3{line-height:1.2}
a{color:#154da2} a:focus-visible,summary:focus-visible,.diagram:focus-visible{outline:2px solid #154da2;outline-offset:3px}
.quiet{color:#41536a}.metrics{display:flex;flex-wrap:wrap;gap:.55rem;margin:1rem 0}
.metric,.pill{background:#fff;border:1px solid #bbc9db;border-radius:.35rem;padding:.2rem .55rem;display:inline-block}
.panel,details{background:#fff;border:1px solid #bbc9db;border-radius:.5rem;padding:.8rem;margin:.75rem 0}
summary{cursor:pointer;font-weight:650}.diagram{max-width:100%;overflow:auto;background:#fbfdff;margin-top:.7rem;border:1px solid #d5deeb}
.diagram svg{display:block;max-width:none}.edge{fill:none;stroke:#54677b;stroke-width:1.2;opacity:.76;pointer-events:stroke}
.edge:hover{stroke:#0b3886;stroke-width:3;opacity:1}.node rect{fill:#fff;stroke:#506a89;stroke-width:1.3}
.node.claimed rect{fill:#e3f2ff}.node.review rect{fill:#fff0c9}.node.blocked rect{fill:#ffdddd}
.node.deferred rect{fill:#eef0f4;stroke-dasharray:4 2}.node.stalled rect{fill:#f4e3ff}
.node:hover rect,.node:focus rect{stroke:#154da2;stroke-width:3}.node text{text-anchor:middle;fill:#18263a;font:650 12px system-ui}
.node .state{font-size:10px;font-weight:500}.index{padding-left:0;list-style:none}
.task{border-top:1px solid #d5deeb;padding:.65rem;scroll-margin-top:1rem}
.task:target{background:#fff0c9;outline:2px solid #7d5102}.task p{margin:.25rem 0}
.trail{display:flex;flex-wrap:wrap;align-items:center;gap:.25rem .4rem}.trail a{white-space:nowrap}
</style></head><body><main>
<h1>{{project}}: Open work dependency graph</h1>
"""


def task_link(key: str) -> str:
    return f'<a href="#{key}">{key}</a>'


def links(keys) -> str:
    return ", ".join(map(task_link, sorted(keys, key=task_number))) or "None"


def render(rev: str, date: str, tasks: list[Task]) -> str:
    active, needs = dependencies(tasks)
    by_id = {task.id: task for task in tasks}
    unlocks = {key: set() for key in active}
    for key, deps in needs.items():
        for dep in deps:
            unlocks[dep].add(key)
    try:
        order = list(TopologicalSorter(needs).static_order())
    except CycleError as error:
        raise ValueError("unfinished dependency cycle: " + " -> ".join(error.args[1])) from error
    chains, reach = {}, {}
    for key in order:
        prior = max((chains[d] for d in needs[key]), key=lambda seq: (len(seq), seq), default=())
        chains[key] = prior + (key,)
    for key in reversed(order):
        reach[key] = set().union(*(reach[d] | {d} for d in unlocks[key]))
    depth = {key: len(chain) - 1 for key, chain in chains.items()}
    groups = components(needs, unlocks)
    clusters = [group for group in groups if len(group) > 1]
    isolated = {next(iter(group)) for group in groups if len(group) == 1}
    statuses = Counter(t.get("status") for t in active.values())
    ready = {key for key, t in active.items() if t.get("status") == "open" and not needs[key]}
    edge_count = sum(map(len, needs.values()))
    completed = {key: set(task.depends_on()) - needs[key] for key, task in active.items()}
    teams = defaultdict(list)
    for key, task in active.items():
        teams[task.get("team")].append(key)

    def source_link(key):
        path = quote(by_id[key].path.as_posix())
        return f'<a href="{REPO_URL}/blob/{rev}/{path}">{key}</a>'

    def label(key):
        return f'{task_link(key)} — {escape(active[key].get("title"))}'

    parts = [
        PAGE_START,
        f'<p>Committed snapshot: {date} (<a href="{REPO_URL}/commit/{rev}"><code>{rev[:8]}</code></a>). '
        'Includes every task not marked done. Uncommitted edits and updates on other branches are not included.</p>',
        '<nav><a href="#overview">Review findings</a> · <a href="#graphs">Dependency graphs</a> · '
        '<a href="#isolated">Isolated tasks</a> · <a href="#index">Task index by team</a></nav>',
        f'<div class="metrics"><span class="metric"><strong>{len(active)}</strong> unfinished</span>'
        + "".join(f'<span class="metric"><strong>{statuses[s]}</strong> {s}</span>' for s in STATUSES if s != "done")
        + '</div>',
        '<section id="overview" class="panel"><h2>Review findings</h2>'
        f'<p><strong>Open tasks with no unfinished declared prerequisites: {len(ready)}.</strong> Task notes, '
        'open decisions and active PRs can impose other gates.</p>',
        f'<p><strong>{edge_count} unfinished dependency links</strong> across {len(clusters)} linked clusters; '
        f'{len(isolated)} tasks have no unfinished incoming or outgoing links. '
        f'{sum(map(len, completed.values()))} already-satisfied prerequisite links appear only in the index. '
        'No missing prerequisites or cycles in the unfinished graph.</p>',
    ]
    if edge_count:
        parts.append('<h3>Tasks with the most downstream work</h3><ol>')
        gates = sorted((key for key in active if reach[key]), key=lambda key: (-len(reach[key]), task_number(key)))
        for key in gates[:5]:
            parts.append(f'<li>{label(key)} ({active[key].get("status")}): {len(unlocks[key])} direct, '
                         f'{len(reach[key])} total downstream.</li>')
        longest = max(chains.values(), key=lambda seq: (len(seq), seq))
        trail = ' <span aria-hidden="true">→</span> '.join(map(task_link, longest))
        parts.append(f'</ol><h3>Longest declared sequence: {len(longest)} unfinished tasks</h3>'
                     f'<p class="trail">{trail}</p><p class="quiet">Dependency depth, not elapsed time or scheduling priority.</p>')
    parts.append(f'<details><summary>Open tasks with no unfinished declared prerequisite ({len(ready)})</summary>'
                 f'<p>{links(ready)}</p></details></section>')
    parts.append('<section id="graphs"><h2>Dependency graphs</h2><p><strong>Arrow direction: prerequisite → dependent.</strong> '
                 'Expand a cluster, scroll its diagram horizontally if needed, and select any node to jump to its task details.</p>')
    for i, group in enumerate(clusters, 1):
        heads = {key for key in group if not needs[key]}
        head = min(heads, key=lambda key: (-len(reach[key]), task_number(key)))
        title = escape(active[head].get("title"))
        count = sum(len(needs[key]) for key in group)
        parts.append(f'<details{" open" if i == 1 else ""}><summary>{i}. {head}: {title} — {len(group)} tasks, {count} arrows</summary>'
                     f'<p class="quiet">Heads of this cluster: {links(heads)}</p>'
                     f'<div class="diagram" tabindex="0" role="region" aria-label="Scrollable cluster {i}">')
        parts.extend(diagram(group, i, active, needs, depth))
        parts.append('</div></details>')
    if not clusters:
        parts.append('<p>No linked clusters in this snapshot.</p>')
    parts.append(f'</section><section id="isolated"><details><summary>Isolated tasks ({len(isolated)})</summary>'
                 '<p>These have no links to other unfinished tasks; some depend on completed work.</p>')
    for team, keys in sorted(teams.items()):
        subset = isolated.intersection(keys)
        if subset:
            parts.append(f'<p><strong>{escape(team)}:</strong> {links(subset)}</p>')
    parts.append('</details></section><section id="index"><h2>Task index by team</h2>'
                 '<p>Select a task in the graph or use your browser’s find command to locate an ID or title.</p>')
    for team, keys in sorted(teams.items()):
        parts.append(f'<details><summary>{escape(team)} ({len(keys)})</summary><ul class="index">')
        for key in sorted(keys, key=task_number):
            task = active[key]
            done = ", ".join(map(source_link, sorted(completed[key], key=task_number))) or "None"
            parts.append(f'<li class="task" id="{key}"><strong>{source_link(key)} — {escape(task.get("title"))}</strong> '
                         f'<span class="pill">{task.get("status")} · {escape(task.get("priority"))}</span>'
                         f'<p>Waits on: {links(needs[key])} · Directly unlocks: {links(unlocks[key])}</p>'
                         f'<p class="quiet">Completed prerequisites: {done}</p></li>')
        parts.append('</ul></details>')
    parts.append('</section></main></body></html>')
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/{{base_branch}}", help="committed snapshot to report (default: origin/{{base_branch}})")
    parser.add_argument("--output", type=Path, required=True, help="path for the generated HTML file")
    args = parser.parse_args(argv)
    try:
        rev, date, tasks = read_snapshot(ROOT, args.ref)
        args.output.write_text(render(rev, date, tasks), encoding="utf-8")
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as error:
        parser.exit(1, f"Dependency graph: {error}\n")
    print(f"Wrote {args.output} from {rev[:8]}")


if __name__ == "__main__":
    main()
