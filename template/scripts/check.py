"""Run the project checks and print a Markdown result for the pull request.

    python scripts/check.py

The project's own checks are in scripts/checks.json, a list like
[{"name": "Unit tests", "command": "npm test"}]. Each command runs from the repository root.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_BRANCH = "{{base_branch}}"
TASK_CHECKS = (
    ("Reading lists and links", [sys.executable, "scripts/context/context.py", "check"]),
    ("Task tooling tests", [sys.executable, "-m", "pytest", "-q", "tests/tooling"]),
)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def task_files_check() -> tuple[str, list[str]]:
    command = [sys.executable, "scripts/tasks/boards.py", "--validate"]
    for ref in (f"refs/remotes/origin/{BASE_BRANCH}", f"refs/heads/{BASE_BRANCH}"):
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref], cwd=ROOT,
                          stdout=subprocess.DEVNULL).returncode == 0:
            command += ["--base", ref]
            break
    return "Task files", command


def main() -> int:
    project = json.loads((ROOT / "scripts/checks.json").read_text(encoding="utf-8"))
    rows, failed = [], False
    for name, command in (task_files_check(), *TASK_CHECKS, *((c["name"], c["command"]) for c in project)):
        print(f"== {name}", flush=True)
        ok = subprocess.run(command, cwd=ROOT, shell=isinstance(command, str)).returncode == 0
        failed |= not ok
        rows.append(f"| {name} | {'pass' if ok else 'FAIL'} |")
    dirty = " with uncommitted changes" if git("status", "--porcelain") else ""
    # A new repository has no commit yet, which is fine: git prints nothing and fails.
    commit = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    print(f"\nChecked `{commit or 'no commit yet'}`{dirty}\n\n| Check | Result |\n| --- | --- |")
    print("\n".join(rows))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
