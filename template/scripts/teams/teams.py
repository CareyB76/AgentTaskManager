#!/usr/bin/env python3
"""Read docs/teams/teams.yml and resolve which team owns a path.

Usage:
    python scripts/teams/teams.py owner PATH [PATH ...]
    python scripts/teams/teams.py alias NAME      # a name or alias -> team id
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs" / "teams" / "teams.yml"


@dataclass(frozen=True)
class Team:
    id: str
    name: str
    mission: str
    aliases: tuple[str, ...]
    id_block: tuple[int, int]
    paths: tuple[str, ...]


def load(manifest: Path = MANIFEST) -> list[Team]:
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    teams = []
    for t in data["teams"]:
        lo, hi = t["id_block"]
        teams.append(
            Team(
                id=t["id"],
                name=t["name"],
                mission=t["mission"],
                aliases=tuple(t.get("aliases") or ()),
                id_block=(int(lo), int(hi)),
                paths=tuple(t.get("paths") or ()),
            )
        )
    return teams


def ownership_rules(teams: list[Team]) -> list[tuple[str, str]]:
    """(pattern, team id) pairs, including each team's implied docs folders."""
    rules = [(p, t.id) for t in teams for p in t.paths]
    for t in teams:
        rules.append((f"docs/teams/{t.id}/", t.id))
        rules.append((f"docs/tasks/{t.id}/", t.id))
    return rules


def matches(pattern: str, path: str) -> bool:
    if pattern == "*":
        return True
    return path.startswith(pattern) if pattern.endswith("/") else path == pattern


def owner_of(path: str, teams: list[Team]) -> str | None:
    """The team whose most specific (longest) path pattern matches, or None."""
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    best: tuple[int, str] | None = None
    for pattern, team in ownership_rules(teams):
        if matches(pattern, path) and (best is None or len(pattern) > best[0]):
            best = (len(pattern), team)
    return best[1] if best else None


def resolve_alias(name: str, teams: list[Team]) -> str | None:
    """Map a team id, name or alias (any case) to its team id."""
    key = name.strip().lower()
    for t in teams:
        if key in {t.id, t.name.lower(), *(a.lower() for a in t.aliases)}:
            return t.id
    return None


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in {"owner", "alias"}:
        print(__doc__, file=sys.stderr)
        return 2
    teams = load()
    if argv[0] == "owner":
        for p in argv[1:]:
            print(f"{p}\t{owner_of(p, teams) or '-'}")
        return 0
    team = resolve_alias(" ".join(argv[1:]), teams)
    print(team or "-")
    return 0 if team else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
