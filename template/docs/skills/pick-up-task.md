---
name: pick-up-task
description: Use at the start of a work session to pick an eligible task, claim it, and close it out.
---

# Pick up a task

1. **Orient.** Fetch `{{base_branch}}`. Read the open questions, the team's charter, status and board, and
   the open pull requests.
2. **Pick** by the [rules](../tasks/README.md#picking-a-task). Leave `research`, `bench` and
   `hardware` tasks to their own cycles and to {{owner}}. If nothing is eligible, say so and stop.
3. **Claim** by the [claim steps](../tasks/README.md#claim-before-work). For a `stalled` task, keep
   its branch and any open draft pull request, and merge `{{base_branch}}` into it.
4. **Work** on the named branch, inside the team's paths and `touches:`. Add Notes as you go.
5. **Hand over:** set `status: review` in the work pull request and wait for {{owner}}.
6. **Close out** after the merge, in a pull request: set `status: done` and `done_at`, `git mv` the
   file to `done/`, regenerate the boards and update the team's `status.md` if its focus changed.

Can't finish? Set `blocked` with the reason, or back to `open` with the claim fields cleared. Keep
the Notes.
