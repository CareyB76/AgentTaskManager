# Dispatcher and `automations.md`

The dispatcher is one VS Code chat that runs your scheduled skills in turn. When a job is due, it launches the
matching automation, waits for it to finish, records the result and chooses the next one.

It is an optional part. If your project has no `docs/skills/automations.md`,
[add the part](../INSTALL.md#add-a-part-later) first.

**The kit's dispatcher has not had a full run yet.** Don't skip its test.

| File in your project | What it is for |
| --- | --- |
| [`docs/skills/automations.md`](../template/docs/skills/automations.md) | The list of jobs, their schedules, the setup steps and the prompts to copy |
| [`docs/skills/automation-dispatcher.md`](../template/docs/skills/automation-dispatcher.md) | The rules the dispatcher follows. You rarely need to change it |

## Do you need it?

Use it when several scheduled jobs change the same repository and shouldn't overlap. For one or two jobs, give
each automation its own schedule instead.

Know its limits first:

- It runs only while VS Code, its chat and the computer are running. It doesn't restart itself.
- It is written for Windows, because it uses PowerShell and keeps its state under `%LOCALAPPDATA%`.
- Jobs run one at a time, except the Test Cycle, which runs beside them. A job that runs past its time limit
  holds the others until its session is idle.
- A due job can wait for the Dev Cycle that is running, which may take up to 4 hours, and for other jobs that
  were due before it.
- Dispatchers in two projects on one computer don't know about each other.

## Set it up

1. Run each skill you plan to schedule once by hand, and fix whatever stops it.
2. Check that VS Code shows **Automations** in the Agents window. [INSTALL.md](../INSTALL.md#dispatcher) covers
   this, and VS Code's [automations guide](https://code.visualstudio.com/docs/agents/run/automations) explains
   the form.
3. In `docs/skills/automations.md`, delete the rows you don't want and merge that change. The dispatcher stops
   if a listed automation doesn't exist.
4. Follow **Set up the dispatcher** in the same file. You create one automation for each row, with its own
   schedule disabled, and two temporary ones for the test.
5. Run the test. It passes if each run has its own dispatch id, chat and final status, and the second starts
   only after the first is idle.

Name each automation exactly as the table does.

### Names and labels

All projects on a computer share one list of automations, so each name starts with your project's **label**, such
as `GS Dev Cycle`. You choose the label at setup. It also names the dispatcher chat, the `TEMP` test automations
and the state folder. It is in `docs/project.md`. Give every project a different one.

Before creating an automation, the agent looks for its name in the VS Code list. If it is taken, the agent stops,
creates nothing and tells you which one. It never renames or replaces the existing automation. If you create
automations yourself, make the same check: don't count on VS Code to refuse a second one with the same name.

**A project set up without a label keeps its full name** in all of these places. Don't add a label once its
automations exist, because they and the saved state would no longer match. If none exist yet, it can take a label
when you [upgrade it](../skills/setup.md#upgrade-a-20-project).

"Agents may merge" in `docs/project.md` should include claims. Otherwise each scheduled Dev Cycle opens a claim
and stops until you merge it.

## Start, check and stop it

**Start or resume:** open a VS Code chat titled `<label> Dispatcher` and send the start prompt from
`automations.md`. That message approves launching every listed job until you stop it. It doesn't approve
merging or anything else.

**Check:** the chat reports each job with its link, times and result.

| Result | Meaning |
| --- | --- |
| `succeeded` | The skill finished |
| `no-work` | There was nothing to do |
| `blocked` | It needs something, often a decision or a merge from you |
| `failed` | It ran and didn't finish properly |
| `abandoned` | Its session ended without recording a result |
| `timed-out` | It passed its time limit and hasn't gone idle |

**Stop:** say "Stop the dispatcher". The active job finishes first.

**After a restart of VS Code or the computer:** send the start prompt again. It compares its saved records with
the sessions before it launches anything. If it reports a lock left by an earlier chat, or a record it can't
match, it waits for you and doesn't repair it.

**Paused jobs:** two failed or abandoned runs in a row pause a job, and the chat tells you the cause. Some
pauses end by themselves once the cause is fixed. Others wait for you. The exact rules are in
[automation-dispatcher.md](../template/docs/skills/automation-dispatcher.md).

## Read `automations.md`

Each row in the table is one job:

| Column | Meaning |
| --- | --- |
| Automation | The exact name of the automation in VS Code |
| Schedule | When the job is due, in your project's time zone |
| Skill | The skill it runs, and any limit, such as "one cycle" |
| Status file | Where the job records its result. Each job needs its own |
| Time limit | How long it may run before the dispatcher reports it |
| Lane | `main` runs one at a time. `test` is only for the Test Cycle |
| May merge | What it may merge. It can't allow more than `docs/project.md` does |

A due Dev Cycle goes first, but not again while a job that was already due when the last one ended is still
waiting. Among the other jobs, the one that has been due longest goes first. Table order only settles a tie.

**Not dispatched** in the Lane column means the dispatcher ignores the row, and the automation runs on its own
schedule in VS Code.

The table is a record that the dispatcher reads. Editing it doesn't create, change or remove anything in VS
Code.

## Change a job

Make table changes in a pull request. After it merges, update the dispatcher's checkout, stop the dispatcher
and start it again.

| To | Do |
| --- | --- |
| Change when a dispatched job runs | Edit **Schedule**, then restart. The next due time is saved, so ask the dispatcher to work it out again from the new schedule |
| Change when a "not dispatched" job runs | Edit **Schedule**, and change the schedule of the automation in VS Code to match |
| Change what a job does | Edit its skill. The saved prompt stays the same |
| Turn a job off for now | Tell the dispatcher "Pause `<automation>`". It stays paused until you say "Resume `<automation>`" |
| Turn a job off for good | Delete its row, restart, then delete or disable the automation in VS Code |
| Turn a job on | Add its row back, create the automation with its schedule disabled, then restart |
| Add a new job | See [Add your own skill](add-a-skill.md#add-it-to-the-dispatcher) |

Keep the schedule of a dispatched automation disabled in VS Code. If it's on, the job can start twice.

## Go back to separate schedules

Stop the dispatcher and let the active job finish. Ask the agent to set the mode in `dispatcher.json` to
`standalone`, then turn on each automation's own schedule in VS Code. In this mode nothing keeps jobs apart,
except that a Dev Cycle stops if another agent session is active.
