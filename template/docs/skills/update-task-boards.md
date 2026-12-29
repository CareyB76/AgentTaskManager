---
name: update-task-boards
description: Use for "Update the task boards", by hand or on a schedule - mark tasks done once their work has merged and rebuild the boards, by pull request or, if the project allows it, a direct commit of the boards.
---

# Update the task boards

Work pull requests leave the [boards](../tasks/README.md#boards) alone, so tasks finished in parallel don't
conflict on them. This skill catches the boards up afterwards. It is separate from the Dev Cycle
because a cycle ends before its work merges.

"Board updates" in [project settings](../project.md) says how the boards reach `{{base_branch}}`:

| Setting | Boards | Finished tasks |
| --- | --- | --- |
| `Pull request` | In the update's pull request | In the same pull request |
| `Direct commit` | Committed to `{{base_branch}}` by `publish_boards.py` | In a pull request without boards |

## Guards

- Never merge the pull request. Never push to `{{base_branch}}` yourself; only `publish_boards.py` may, and it
  checks the setting.
- Keep one update open at a time. If a pull request from a `docs/update-task-boards-` branch is
  already open, update that one.
- If you can't read the state of a task's pull request, leave the task as it is and report it.

## Steps

1. Fetch `{{base_branch}}` and read the setting there. With `Direct commit`, run
   `python scripts/tasks/publish_boards.py`. If it says to use a pull request, follow the `Pull request` row for
   this run and report why. If it names bad task files, report them and stop.
2. Create `docs/update-task-boards-<date>` from the latest `{{base_branch}}`. If an update is open, merge
   `{{base_branch}}` into its branch instead.
3. Find the finished tasks: `status: review` on `{{base_branch}}`, with the pull request from the task's
   `branch` merged into `{{base_branch}}`. Leave a task in `review`, and report it, if its pull request or
   Notes name work or a test that is still to do.
{{#research_cycle}}
   Leave `research` tasks to the [Research Cycle](research-cycle.md), which waits for {{owner}}'s answer.
{{/research_cycle}}
4. For each one, set `status: done` and `done_at` to the merge date, and `git mv` the file to the
   team's `done/` folder. Change nothing else about a task here.
5. Run `python scripts/tasks/boards.py`, unless step 1 updated the boards directly. Then run `git add -A` and
   `python scripts/check.py`. Moving a file can break links to it and inside it; fix the ones the check names.
6. If nothing changed, say so and stop. Otherwise commit, push and open the pull request. List each
   finished task with its merged pull request, and paste the check result.

With `Direct commit`, the boards show the finished tasks after that pull request merges and this skill runs
again.

## Run it on a schedule

Every 6 hours is enough for most projects, since agents read the current board with
`python scripts/tasks/boards.py --show <team>`. Schedule it only when {{owner}} asks. Name it
`{{label}} Task Boards`. First list what is already scheduled, for every project, or ask {{owner}} to. If that name
is taken, stop and report it; don't create, rename or replace anything. Use this prompt:

```text
Run the update-task-boards skill in docs/skills/update-task-boards.md for {{repository}}. Follow "Board updates" in docs/project.md. Never merge a pull request.
```
{{#dispatcher}}

With the dispatcher, use its row and prompt in [automations](automations.md) instead.
{{/dispatcher}}

## Report

The pull request or board commit, the tasks marked done, and any left in `review` with the reason.
