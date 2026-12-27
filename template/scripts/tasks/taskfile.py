"""Read and edit task file headers (docs/tasks/<team>/TASK-NNNN-title.md).

The header is the block of `key: value` lines at the top of the file, ended by the
first blank line. Values may carry a trailing `# comment`, except free-text fields
(`title`), where `#` is part of the value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

STATUSES = ("open", "claimed", "review", "stalled", "blocked", "deferred", "done")
PRIORITIES = ("P0", "P1", "P2", "P3")
KINDS = ("code", "docs", "design", "spike", "hardware", "bench", "research")
# Kinds that belong to an optional part, and the skill that part adds.
OPTIONAL_KINDS = {"bench": "bench-test.md", "research": "research-cycle.md"}
# How a research task ends. The last two drop the idea, so nothing may stay queued behind it.
VERDICTS = ("take-now", "next", "park", "reject")
DROPPED = ("park", "reject")
# How a bench test ended. Only a pass can be done.
RESULTS = ("pass", "fail")
FIELD = re.compile(r"^([a-z_]+):[ \t]?(.*)$")
NAME = re.compile(r"^TASK-(\d+)-[\w.-]+\.md$")
FREE_TEXT = frozenset({"title"})
COMMENT = re.compile(r"\s+#.*$")


@dataclass
class Task:
    path: Path
    header: dict[str, str]

    @property
    def id(self) -> str:
        return self.header.get("id", "")

    @property
    def number(self) -> int:
        return int(self.id.split("-")[1])

    def get(self, key: str) -> str:
        return self.header.get(key, "")

    def depends_on(self) -> list[str]:
        return re.findall(r"TASK-\d+", self.get("depends_on"))


def header_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        if not line.strip():
            break
        lines.append(line)
    return lines


def parse_header(text: str) -> dict[str, str]:
    header: dict[str, str] = {}
    for line in header_lines(text):
        m = FIELD.match(line)
        if m:
            key, value = m.group(1), m.group(2)
            header[key] = (value if key in FREE_TEXT else COMMENT.sub("", value)).strip()
    return header


def read(path: Path) -> Task:
    return Task(path, parse_header(path.read_text(encoding="utf-8-sig")))
