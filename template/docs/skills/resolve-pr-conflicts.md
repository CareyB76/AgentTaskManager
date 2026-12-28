---
name: resolve-pr-conflicts
description: Resolve conflicts on eligible non-draft PRs without merging PRs or rewriting history.
---

# Resolve PR conflicts

1. Select only open, non-draft PRs with verified conflicts and authorization to update their branches. Skip active writers, uncertain states, and branches you cannot update safely.
2. Use a clean, isolated worktree. Fetch the latest PR head and base, then merge the base into the PR branch. Preserve both changes' intended behavior; stop for a human decision if the correct resolution is unclear. For a [generated board](../tasks/README.md#boards), take the base's version; a [board update](update-task-boards.md) rebuilds it later.
3. Review the diff and run relevant checks. Recheck PR state and both remote refs before a normal fast-forward update of the PR branch. If either moved, reassess instead of force-pushing.
4. Report conflicts resolved, checks, and skipped PRs. Do not merge an implementation PR or change its review state.
