---
name: automations
description: Use to create or change the scheduled agent automations; lists each one's schedule, skill and merge rights.
---

# Automations

**None are created yet.** First run each cycle once by hand. An agent never
creates, enables or changes one unless {{owner}} asks.

A worker runs a skill from this folder. Change what it does by editing the skill in a pull request,
not its saved prompt. Times are {{time_zone}}. "May merge" can't exceed
[project settings](../project.md).

| Automation | Schedule | Skill | Status file | Time limit | Lane | May merge |
| --- | --- | --- | --- | --- | --- | --- |
| {{project}} Dev Cycle | hourly at :30 | [dev-cycle](dev-cycle.md), one cycle | `dev-cycle.json` | 4 h | main | its claim, if settings allow |
| {{project}} PR Feedback | every 4 hours at :45 | [address-pr-feedback](address-pr-feedback.md) | `pr-feedback.json` | 1 h | main | nothing |
| {{project}} PR Conflicts | every 2 hours at :15 | [resolve-pr-conflicts](resolve-pr-conflicts.md) | `pr-conflicts.json` | 1 h | main | nothing |
| {{project}} Task Boards | every 6 hours at :10 | [update-task-boards](update-task-boards.md) | `task-boards.json` | 1 h | main | nothing; commits boards directly if settings allow |
| {{project}} Question Triage | daily 06:00 | [triage-open-questions](triage-open-questions.md), up to three | `question-triage.json` | 1 h | main | nothing |
{{#research_cycle}}
| {{project}} Research Cycle | daily 03:00 | [research-cycle](research-cycle.md), one idea | `research-cycle.json` | 3 h | main | nothing |
{{/research_cycle}}
{{#test_cycle}}
| {{project}} Test Cycle | every 2 hours, and after a Dev Cycle | [test-cycle](test-cycle.md), software checks only, up to four | `test-cycle.json` | 1 h | test | nothing |
{{/test_cycle}}
| {{project}} Merged-PR Review | daily 00:00 | [review-merged-prs](review-merged-prs.md), last 24 hours | none | none | **not dispatched** | nothing |
| {{project}} Worktree Hygiene | every 6 hours at :20 | [worktree-hygiene](worktree-hygiene.md) | none | none | **not dispatched** | nothing |
| {{project}} PR Summary | daily 07:00 | [pr-executive-summary](pr-executive-summary.md) | none | none | **not dispatched** | nothing |

Workers marked not dispatched keep their own schedules. The names start with the
project because all projects on a computer share one catalog.

If two projects run dispatchers on one computer, they don't know about each other. Two Dev Cycles can then run
at once, one per project.

## Set up the dispatcher

Do these in order. Each needs {{owner}}, in VS Code.

1. **Create the workers.** For each dispatched row: Copilot on this computer, workspace
   `{{project}}`, worktree isolation from `{{base_branch}}`, schedule **disabled**, and the prompt below.
2. **Create two test workers**, `TEMP {{project}} Fast` and `TEMP {{project}} Slow`, with no
   schedule. Their prompt is the handoff block alone, for test mode, writing only their own status
   file. Slow waits two minutes before it finishes.
3. **Test the loop.** In a chat titled "{{project}} Dispatcher", send the test prompt. It passes if
   each run has its own dispatch id, chat and final status, and the second starts only after the first
   is idle.
4. **Save a copy** of each worker's settings in `automation-status\rollback\`, without credentials.
5. **Start it** with the start prompt.

Start prompt:

```text
Start the {{project}} dispatcher: run docs/skills/automation-dispatcher.md for {{repository}} in managed mode, with the state folder %LOCALAPPDATA%\{{slug}}\automation-status\. Report each dispatch, its chat link, times and final status.
```

Test prompt:

```text
Run docs/skills/automation-dispatcher.md for {{repository}} in test mode, with the state folder %LOCALAPPDATA%\{{slug}}\dispatcher-smoke-test\. Launch only "TEMP {{project}} Slow", then "TEMP {{project}} Fast". Then stop and release the lock. Don't change any automation or repository file.
```

## Worker prompt

Fill in the skill and status file from the table. Leave the handoff out for rows marked not dispatched.

```text
Run the <skill> skill in docs/skills/<skill>.md for {{repository}}<, with any limit from the table>. Never merge anything docs/project.md does not allow.

Dispatcher handoff:
Before doing work, read dispatcher.json and <status file> in %LOCALAPPDATA%\{{slug}}\automation-status\. In managed mode, wait up to 5 minutes for a requested entry for this exact automation with a dispatch ID and an expectedSessionResource whose session ID is this session's. Atomically claim it as running with the chat link and start time. If it is absent, invalid or mismatched, do no work and do not overwrite it. When the skill finishes, atomically write the same dispatch ID, the final status (succeeded, no-work, blocked or failed), the finish time, a short summary and the PR numbers. Never report success if that write failed. Write through a unique .tmp file beside the target. In standalone mode, run the skill normally.
```

Machine notes, such as tool paths and how `gh` signs in, go at the end of the saved prompt. Never put
credentials there.

## Add a worker

Add a row in a pull request, create it with its schedule disabled, run it once through the test prompt
under a `TEMP` name, then restart the dispatcher.

## Go back to separate schedules

Stop the dispatcher and let the active worker finish. Set the mode to `standalone`, then turn the
workers' own schedules on. Keep the automations and their history.
