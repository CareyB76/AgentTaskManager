---
name: dev-cycle
description: Use for "Run a Dev Cycle" or "Run N Dev Cycles" - claim one eligible task, do it, and leave a checked pull request ready for review.
---

# Dev Cycle

One cycle takes one task from `{{base_branch}}` to a pull request ready for {{owner}}'s review. "Run N Dev
Cycles" repeats this for N different tasks. A team or filter narrows the choice.

## Guards for unattended runs

{{#dispatcher}}
- Read `dispatcher.json` and this worker's status file in the
  [state folder](automation-dispatcher.md#state).
  - `managed` mode: continue only if this worker's record is `running` and its dispatch and session
    ids match this session. Otherwise stop without changes.
  - `standalone` mode, or no readable state: if another agent session for this repository is
    active, or you can't tell, stop and say why.
{{/dispatcher}}
{{^dispatcher}}
- If another agent session for this repository is active, or you can't tell, stop and say why.
{{/dispatcher}}
- Take only the [kinds](../tasks/README.md#kinds) marked Dev Cycle.

## Steps

1. Pick and claim as in [pick-up-task](pick-up-task.md). If the claim isn't on `{{base_branch}}` yet, because
   {{owner}} merges claims or the merge is blocked, report the claim pull request and stop.
2. Create the named branch from `{{base_branch}}`, or merge `{{base_branch}}` into the one you are resuming.
3. Do the work with its tests and documentation. Follow [branch-and-commit](branch-and-commit.md).
4. Set the task to `review` and run `python scripts/check.py`. Don't commit
   [boards](../tasks/README.md#boards); [a board update](update-task-boards.md) does that after the merge.
5. Open the pull request from the template with the check result. Keep it a draft until you have
   verified the work. Say what you tested, any limits and what a person still needs to test.
6. Start the next cycle from `{{base_branch}}`, not from an unmerged branch.

Never merge a work pull request or push to `{{base_branch}}`.

## Filing a prerequisite

If the task needs work outside its `touches:`, file that work instead of widening `touches:`:

1. Reuse an existing task if there is one. Otherwise follow [create-task](create-task.md) and file
   it with the owning team. If it needs a decision first, record the question instead.
2. In the same task-only pull request, add the id to this task's `depends_on`, explain it in Notes,
   and release the claim: `open` if nothing was pushed, `stalled` with its `branch` if something was.
3. Leave the pull request for {{owner}}, and don't start the prerequisite in this cycle.

## Report

List the pull requests ready for review, the check results and blockers. A filed prerequisite
leaves the cycle blocked, not finished. Say that "Update the task boards"
marks the tasks done once their pull requests are merged.
