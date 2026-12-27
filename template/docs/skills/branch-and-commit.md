---
name: branch-and-commit
description: Prepare focused branches and commits without publishing unapproved or unrelated changes.
---

# Branch and commit

1. Check the current branch and worktree. Preserve unrelated edits. Start a scoped branch from the current base or accepted claim. Use a separate worktree when it prevents interference.
2. Stage only intended files; review the staged diff for secrets, unrelated work, generated output, and accidental changes. Run `python scripts/check.py` and `git diff --cached --check`; record limits and failures.
3. Commit focused, working steps with imperative messages and the project's approved identity and trailers. Do not amend or rewrite existing history without explicit approval.
4. Push only authorized branches. Use the [PR template](../../.github/PULL_REQUEST_TEMPLATE.md) and include the actual validation results. Respect required reviews and checks; don't push directly to a protected base or bypass protection.
