---
name: automation-dispatcher
description: Use for "Start the {{project}} dispatcher" or to resume it - one local chat that launches the registered worker automations in turn.
---

# Automation dispatcher

One local chat, the controller, launches each worker automation when it is due and waits for it to
finish. Workers are listed in [automations](automations.md). It isn't a background service: it stops
when VS Code, the chat or the computer does, and is started again by hand.

{{owner}}'s start message approves launching every registered worker whenever it is due, until the loop
stops. Don't ask again for each launch. It approves nothing else: the controller never edits, commits
or pushes repository files, and workers keep their own limits.

## What it needs

- A VS Code chat titled **{{project}} Dispatcher** with the local Agent Host tools
  `listAutomations` and `runAutomation`. An automation run doesn't have them, so the controller must
  be a chat. Use a different title for each project on the computer.
- PowerShell for the state files. On another system, use an equivalent folder outside the repository.
- Each worker saved as an automation with the exact name in the registry.

## State

Everything is under `%LOCALAPPDATA%\{{slug}}\`, never in the repository and never in another
project's folder: `automation-status\` for managed mode and `dispatcher-smoke-test\` for test mode.
Each holds `dispatcher.json`, one status file per worker and `dispatcher.lock`.

`dispatcher.json` records the mode (`managed`, `test` or `standalone`), the controller's session, the
next due time per worker, the active dispatch{{#test_cycle}}, the test lane{{/test_cycle}}, and the
`pausedWorkers` and `autoRecovered` lists ([pauses](#pauses-and-automatic-recovery)). A worker file
holds one dispatch:

```json
{
  "dispatchId": "unique-guid",
  "automation": "{{project}} Dev Cycle",
  "status": "requested",
  "requestedAt": "2027-01-05T17:00:00Z",
  "expectedSessionResource": null,
  "session": null,
  "startedAt": null,
  "finishedAt": null,
  "summary": null,
  "prs": []
}
```

Write each update to a unique `.tmp` file beside the target, then replace the target atomically.

## Start or resume

1. Confirm the workspace, then find `listAutomations` and `runAutomation`. If they are missing or the
   catalog is loading, retry every 10 seconds, up to 6 times. Then stop and ask {{owner}} to reply
   "try again".
2. Require exactly one runnable automation for each registered name. Stop on a mismatch. Look up ids
   each time; never store them.
3. Take the lock atomically. If another live controller holds it, stop. Never clear a stale lock or
   repair invalid state yourself; report it.
4. Reconcile every `requested` or `running` record with its session before launching anything. If a
   run, session and dispatch id don't clearly match, hold the queue and report it.

## The loop

1. Recheck every [pause](#pauses-and-automatic-recovery). Then work out which workers are due, in the
   project time zone, from the saved due times. Skip paused workers and rows marked **not dispatched**.
2. Choose one for the main queue, so that no worker waits behind one Dev Cycle after another:
   - If another worker was already due when the last Dev Cycle ended, with any result, that worker goes next.
   - Otherwise the Dev Cycle goes first if it is due, then the other workers.

   Among the other workers, the one that has been due longest goes first, then registry order.
3. Write a fresh `dispatchId` with `status: requested`, launch the automation once, and save the
   session it returns as `expectedSessionResource`. If the launch result is unclear, don't retry;
   reconcile.
4. Wait until the worker's file shows `succeeded`, `no-work`, `blocked` or `failed` for that dispatch
   **and** its session is idle. One without the other isn't finished.
5. Save the result and the next due time that is still ahead, report it, and choose again. With nothing due, wait until the next
   due time.

Main-queue workers run one at a time.

{{#test_cycle}}
**Test lane.** The Test Cycle runs in its own lane beside the main queue, one at a time, because it
only writes comments and a temporary worktree. It is due on its schedule and when a Dev Cycle finishes.

{{/test_cycle}}
## When a worker doesn't finish

| Situation | Do |
| --- | --- |
| Session idle or in error, no final status | Mark the dispatch `abandoned`, report it, continue. Never reuse its id |
| Still active, or needs input, past its time limit | Mark it `timed-out`, report it, and hold its lane until the session is idle |
| Session can't be verified | Hold everything for {{owner}} |
| Two failed or abandoned runs in a row | [Pause](#pauses-and-automatic-recovery) that worker and tell {{owner}} the cause |

## Pauses and automatic recovery

Save each pause in `pausedWorkers` in `dispatcher.json`, so a restarted controller can still decide
when to lift it:

- `worker`, and `since`, the time the pause began;
- `cause`: `ci` (a pull request's checks failed), `environment` (a session or handoff fault) or a
  short description of anything else;
- `dispatchIds` of the two runs, and `prs`, the pull requests whose checks failed.

| Cause | Lift the pause when |
| --- | --- |
| `ci` | Every listed pull request is merged, closed, or has all its checks finished and passing. Pending checks keep the pause |
| `environment` | Another worker's run, **requested after `since`**, ends in `succeeded` or `no-work` and its session is verified |

When you lift one, add the worker, the time and the evidence to `autoRecovered` in `dispatcher.json`,
remove the pause, and report it to {{owner}}. Launch the worker at its next due time. Keep each entry
for at least 24 hours.

These wait for {{owner}} instead:

- a worker paused again within 24 hours of its last `autoRecovered` entry;
- a pause with no cause or any other cause, or a `ci` pause that lists no pull request;
- a pause {{owner}} set.

## Modes

- **Managed:** the dispatcher is the only scheduler. The workers' own schedules are off.
- **Test:** launches only the named test workers and uses only the test folder.
- **Standalone:** no dispatcher. Workers may use their own schedules, and the Dev Cycle checks for
  other sessions itself.

## Stop

When {{owner}} says stop, let the active worker finish, save the stopped state, release the lock and
launch nothing more. Never kill a worker's session.
