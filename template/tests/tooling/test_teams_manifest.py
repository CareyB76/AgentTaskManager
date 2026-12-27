"""Checks for docs/teams/teams.yml and scripts/teams/teams.py."""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("teams", ROOT / "scripts/teams/teams.py")
teams_mod = importlib.util.module_from_spec(spec)
sys.modules["teams"] = teams_mod
spec.loader.exec_module(teams_mod)

TEAMS = teams_mod.load()
IDS = [t.id for t in TEAMS]


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, check=True, capture_output=True, text=True)
    return out.stdout.split()


def test_ids_and_aliases_are_unique():
    assert len(IDS) == len(set(IDS))
    keys = [k for t in TEAMS for k in {x.lower() for x in (t.id, t.name, *t.aliases)}]
    assert len(keys) == len(set(keys)), "an alias names two teams"


def test_id_blocks_do_not_overlap():
    blocks = sorted(t.id_block for t in TEAMS)
    for (lo, hi), (next_lo, _) in zip(blocks, blocks[1:]):
        assert lo <= hi < next_lo


def test_owned_paths_exist():
    for t in TEAMS:
        for p in t.paths:
            assert p == "*" or (ROOT / p).exists(), f"{t.id}: {p} does not exist"


def test_every_team_folder_has_a_charter():
    folders = {p.name for p in (ROOT / "docs/teams").iterdir() if p.is_dir()}
    assert folders <= set(IDS), f"unknown team folders: {folders - set(IDS)}"
    for team_id in IDS:
        assert (ROOT / "docs/teams" / team_id / "README.md").exists()


def test_every_tracked_file_has_an_owner():
    orphans = [p for p in tracked() if not teams_mod.owner_of(p, TEAMS)]
    assert not orphans, f"no owner in teams.yml: {orphans[:10]}"


def team(id, paths, aliases=()):
    return teams_mod.Team(id=id, name=id.title(), mission="", aliases=aliases, id_block=(1, 2), paths=paths)


def test_most_specific_path_wins():
    teams = [team("lead", ("*",)), team("app", ("src/",)), team("data", ("src/data/", "schema.json"))]
    cases = {
        "README.md": "lead",
        "src/main.py": "app",
        "./src/data/load.py": "data",
        "schema.json": "data",
        "docs/teams/app/designs/a.md": "app",
        "docs/tasks/data/TASK-1-x.md": "data",
    }
    for path, owner in cases.items():
        assert teams_mod.owner_of(path, teams) == owner, path


def test_aliases_resolve():
    teams = [team("app", (), ("Front End",))]
    assert teams_mod.resolve_alias("front end", teams) == "app"
    assert teams_mod.resolve_alias("App", teams) == "app"
    assert teams_mod.resolve_alias("nobody", teams) is None
