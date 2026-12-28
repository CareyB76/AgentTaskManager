"""Test the kit and build the release package from the current commit.

    python tools/package.py

Writes dist/AgentTaskManager-<version>.zip and its .sha256 file. The version comes from VERSION.
Only committed files are packaged, so commit first.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# What goes in the package. Everything else in the repository is for developing the kit.
CONTENTS = ("README.md", "INSTALL.md", "VERSION", "docs", "setup", "skills", "template")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def main() -> int:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if git("status", "--porcelain"):
        print("There are uncommitted changes. Commit or remove them first.", file=sys.stderr)
        return 1
    if f"## New in {version}\n" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        print(f'README.md has no "New in {version}" section.', file=sys.stderr)
        return 1
    if subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT).returncode:
        print("Tests failed, so no package was built.", file=sys.stderr)
        return 1

    package = ROOT / "dist" / f"AgentTaskManager-{version}.zip"
    package.parent.mkdir(exist_ok=True)
    git("archive", "--format=zip", "--prefix=AgentTaskManager/", f"--output={package}", "HEAD", "--", *CONTENTS)
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    package.with_name(package.name + ".sha256").write_text(f"{digest}  {package.name}\n", encoding="utf-8", newline="\n")
    print(f"Built {package.relative_to(ROOT).as_posix()} from {git('rev-parse', '--short', 'HEAD')}\nSHA-256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
