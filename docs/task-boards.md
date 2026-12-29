# Task boards

The boards are the `README.md` files under `docs/tasks`. They are generated from the task files, so the task
files are always right and a committed board can be behind.

## See the current board

This prints it from the task files in your checkout, without changing anything:

```text
python scripts/tasks/boards.py --show <team>
```

Leave out the team for the overview. Agents use this too, so an old board doesn't mislead them.

## When to update them

Say "Update the task boards" after you merge work. The update does two things:

- It marks each task whose pull request has merged as `done`.
- It rebuilds the boards.

**Marking tasks done is the part that matters for progress.** A task that depends on another becomes available
only when that one is `done`. If a Dev Cycle says nothing is eligible, check whether merged work is still
waiting in `review`.

You don't need an update after every merge, because one update catches up on everything merged so far.

## Why it isn't part of a Dev Cycle

A Dev Cycle ends when its pull request is ready for you, which is before the work merges. At that point the
task isn't done yet.

It also prevents conflicts. If every Dev Cycle rebuilt the boards, two tasks finished in parallel would change
the same lines. Work pull requests therefore change only their own task files, and `scripts/check.py` fails if
one changes a board.

## Choose how updates are made

"Board updates" in `docs/project.md` has two values. Neither causes conflicts between tasks.

| | `Pull request` (default) | `Direct commit` |
| --- | --- | --- |
| Boards | Updated in the pull request | Committed straight to the base branch |
| Marking tasks done | In the same pull request | In its own pull request |
| After you merge that pull request | Everything is current | The boards show the finished tasks after the next update |
| Needs | Nothing extra | A base branch that accepts pushes from the agent |
| Choose it when | You want one step, or the base branch is protected | New tasks, claims and status changes should show on the boards without a review |

A direct commit holds only generated boards. If the base branch refuses it, the update uses a pull request for
that run and tells you why.

To switch, edit "Board updates" in `docs/project.md` and `board_updates` in `scripts/setup.json`, and merge the
change. The setting is read from the base branch, so it has no effect before then.

## Update them on a schedule

Every 6 hours is enough for most projects.

- **Without the dispatcher:** create one automation in your agent's scheduler with the prompt in
  [update-task-boards](../template/docs/skills/update-task-boards.md#run-it-on-a-schedule). Name it
  `<label> Task Boards`, after checking that the name isn't taken.
- **With the dispatcher:** the Task Boards row in `automations.md` already covers it. See
  [Dispatcher](dispatcher.md).

A scheduled update still leaves its pull request for you to merge. If one is open, the next run adds to it
instead of opening another.
