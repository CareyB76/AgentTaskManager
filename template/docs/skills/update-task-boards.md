---
name: update-task-boards
description: Use for "Update the task boards", by hand or on a schedule - mark tasks done once their work has merged, rebuild the boards, and open one pull request with both.
---

# Update the task boards

Work pull requests leave the [boards](../tasks/README.md#boards) alone, so tasks finished in parallel don't
conflict on them. This skill catches the boards up afterwards, in one pull request for {{approver}}.

## Guards

- Never push to `{{base_branch}}`, and never merge the pull request.
- Keep one update open at a time. If a pull request from a `docs/update-task-boards-` branch is
  already open, update that one.
- If you can't read the state of a task's pull request, leave the task as it is and report it.

## Steps

1. Fetch `{{base_branch}}`. Create `docs/update-task-boards-<date>` from it, or merge it into the branch of
   the open update.
2. Find the finished tasks: `status: review` on `{{base_branch}}`, with the pull request from the task's
   `branch` merged into `{{base_branch}}`. Leave a task in `review`, and report it, if its pull request or
   Notes name work or a test that is still to do.
{{#research_cycle}}
   Leave `research` tasks to the [Research Cycle](research-cycle.md), which waits for {{owner}}'s answer.
{{/research_cycle}}
3. For each one, set `status: done` and `done_at` to the merge date, and `git mv` the file to the
   team's `done/` folder. Change nothing else about a task here.
4. Run `python scripts/tasks/boards.py`, then `git add -A` and `python scripts/check.py`. Moving a file can
   break links to it and inside it; fix the ones the check names.
5. If nothing changed, say so and stop. Otherwise commit, push and open the pull request. List each
   finished task with its merged pull request, and paste the check result.

## Run it on a schedule

Every 6 hours is enough for most projects, since agents read the current board with
`python scripts/tasks/boards.py --show <team>`. Schedule it only when {{owner}} asks, with this prompt:

```text
Run the update-task-boards skill in docs/skills/update-task-boards.md for {{repository}}. Open or update one pull request. Never merge it.
```
{{#dispatcher}}

With the dispatcher, use its row and prompt in [automations](automations.md) instead.
{{/dispatcher}}

## Report

The pull request, the tasks marked done, and any left in `review` with the reason.
