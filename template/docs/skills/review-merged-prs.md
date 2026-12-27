---
name: review-merged-prs
description: Review recently merged PRs and propose follow-up tasks for material findings.
---

# Review merged PRs

1. Choose an explicit review window and base branch. List merged PRs in that window, checking for gaps and noting already reviewed PRs. Do not advance the checkpoint if the list is incomplete.
2. Read changes and directly relevant context. Verify each material behavior or reliability finding; record impact and supporting lines. Skip cosmetic issues.
3. Check for fixes or duplicate tasks. Draft actionable follow-up tasks with acceptance evidence and links using [create-task](create-task.md). Do not implement fixes in this run.
4. Publish follow-ups only as authorized by policy. Report PRs reviewed, findings, and any data or verification gaps.
