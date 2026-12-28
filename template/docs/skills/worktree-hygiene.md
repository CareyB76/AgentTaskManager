---
name: worktree-hygiene
description: Audit local worktrees and identify task closeouts or abandoned claims.
---

# Worktree hygiene

1. Audit read-only first. Fetch the current base and complete PR state. Inspect local worktrees, task claims, and active sessions. Stop if evidence is stale or incomplete.
2. Keep the main and current checkouts, active or recently used worktrees, and anything dirty, locked, unverified, or containing unlanded work. Don't assume a squash merge preserved all local commits; check the merged PR head and any local-only history.
3. Recommend closeout for verified merged work; [update-task-boards](update-task-boards.md) does it. Flag inactive claims only after the project's configured threshold and after confirming no live owner or open PR. Preserve unlanded work and record a verified resume point before proposing `stalled`; don't publish private or unreviewed local work.
4. Report proposed task-only changes and exact removal candidates. Remove only an explicitly approved, clean, verified worktree after rechecking it. Never force-remove or delete branches as part of this workflow.
