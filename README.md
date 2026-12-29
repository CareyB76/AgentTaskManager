# Agent Task Manager 2.1

A Markdown task system for projects where people and agents work in parallel. Tasks are files,
teams own paths, an owner claims a task before starting, and open decisions wait in one place.
Agents follow short skills to develop, test and research.

## Start a new project

Get the kit: unzip a release package (`AgentTaskManager-<version>.zip`) or clone this repository. Keep
it outside your project; setup copies what the project needs. Then ask your agent:

```text
Run the setup skill in <path to this kit>/skills/setup.md for <path to the new project>.
```

It inspects the project, asks a few questions, shows the plan and then creates the files. It never
overwrites a file, and it doesn't commit, push or turn on an automation.

You need Git and Python 3.10 or later, with `pytest` and `pyyaml`. **[INSTALL.md](INSTALL.md)** covers
installing them, each setup question, setup without an agent, and common problems.

Once your project is set up, the **[user guide](docs/README.md)** explains the skills, the task boards, the
dispatcher and how to add your own skills.

## Choose the parts you need

Tasks, teams, open questions, the Dev Cycle and the checks are always included. Setup asks about the rest:

| Part | Included by default | What it adds |
| --- | --- | --- |
| Test Cycle | Yes | Agents check pull requests that nobody has tested |
| Research Cycle | Yes | Ideas are judged before they become build tasks |
| Bench tests | No | Sheets and results for physical or hands-on tests that people run |
| Dispatcher | No | Scheduled automations run one after another. Needs VS Code, on Windows as written, and has not had a full run yet |

A part you skip is left out of the project. You can [add it later](INSTALL.md#add-a-part-later).

## What you can ask for afterwards

| Say | Result |
| --- | --- |
| "Create a task to ..." | One task, checked for duplicates and missing decisions |
| "Run a Dev Cycle", "Run a `<team>` Dev Cycle" | One task taken to a pull request ready for review |
| "Update the task boards" | Merged tasks marked done and the boards rebuilt |
| "Run a Test Cycle" (optional) | An untested pull request checked |
| "Run a Research Cycle" (optional) | One idea judged: take now, next, park or reject |
| "Prepare the bench test for TASK-n" (optional) | A test sheet for a person to follow |
| "Start the `<label>` dispatcher" (optional) | Scheduled automations run one after another |

## How the work flows

1. **File** a task with the team that owns the files. An idea of uncertain value can go through
   a Research Cycle first.
2. **Claim** it on the base branch, so two agents never start the same task.
3. **Build** it in a Dev Cycle, which ends with a pull request ready for review.
4. **Test** it, if you chose those parts: agents check the software, and people run any physical test.
5. **Merge.** A person approves all work. You choose at setup whether agents may merge claims and new
   tasks.
6. **Update the boards.** A separate step marks the merged tasks done and rebuilds the boards. Ask for
   it, or schedule it.

Questions only a person can answer go in the open questions files and hold back the tasks that need
them.

## How the task boards are updated

The boards are the `README.md` files under `docs/tasks`, built from the task files. Claims and Dev Cycles
never change them, so tasks finished in parallel don't conflict there. After you merge some work, say
"Update the task boards", or [schedule it](template/docs/skills/update-task-boards.md#run-it-on-a-schedule).
It isn't part of the Dev Cycle, because a cycle ends before its work merges.

"Board updates" in your project's `docs/project.md` decides how the update reaches the base branch:

| Setting | What happens |
| --- | --- |
| `Pull request` (default) | One pull request marks the merged tasks done and updates the boards |
| `Direct commit` | The boards are committed straight to the base branch. Marking tasks done still takes a pull request, and the boards show it the next time the update runs |

Setup asks which you want. To change it later, edit that line in `docs/project.md`, and `board_updates` in
`scripts/setup.json` to match, and merge the change. If the base branch refuses a direct commit, the update
uses a pull request instead.

## What setup creates

```text
CLAUDE.md, AGENTS.md            rules agents read first
docs/project.md                 settings: who decides, what agents may merge
docs/Open-Questions.md          decisions waiting for an answer
docs/tasks/<team>/              tasks and generated boards; finished ones in done/
docs/teams/teams.yml            teams, owned paths and task id ranges
docs/teams/<team>/              charter, status, questions and interfaces
docs/skills/                    the workflows
docs/research/                  evidence behind research verdicts (Research Cycle)
tests/bench/                    test sheets and results (Bench tests)
scripts/check.py                all checks in one command
scripts/checks.json             your project's own build and test commands
scripts/setup.json              your setup answers, used to add a part later
scripts/tasks, teams, context   task checker, boards, team lookup, reading lists
tests/tooling/                  tests for those scripts
```

## New in 2.1

- **No more merge conflicts on the task boards.** Claims and work change only task files, and the check
  fails if they change a board.
- **"Update the task boards"** marks tasks done once their work has merged and rebuilds the boards. Ask
  for it, or schedule it.
- **A [user guide](docs/README.md)** to the skills, the task boards, the dispatcher and adding your own skills.
- **Board updates by pull request or direct commit.** Pull request is the default. A project can let the boards,
  and nothing else, be committed straight to the base branch.
- **`boards.py --show <team>`** prints the current board without changing a file.
- **Dispatcher pauses survive a restart.** It saves why each worker was paused, logs each automatic
  recovery, and lifts an environment pause only after a later run by another worker works.
- **Dispatcher jobs take turns.** Long Dev Cycles no longer keep the other jobs waiting.
- **Short project labels.** Setup asks for one, such as `GS`, and uses it to name the automations, the dispatcher
  chat and the state folder. Projects that already have automations keep their names.
- **A name check before creating an automation.** The agent looks for the name in VS Code's list, and stops if it
  is taken.
- **The checks work on Windows.** They no longer mistake `Task-Template.md` for a task there.
- **Question Triage finds new questions itself.** It marks each one it has handled, so a scheduled run needs no
  starting commit.

To update a 2.0 project, see [upgrading](skills/setup.md#upgrade-a-20-project).

## New in 2.0

- **Optional parts.** Setup asks which you want, and you can add one later.
- **Test Cycle.** Agents check pull requests that nobody has tested.
- **Bench tests** for people. A failed one can't be marked done, so nothing behind it becomes available.
- **Research Cycle.** New ideas are judged before they become build tasks.
- **Automation dispatcher** that runs scheduled workers in turn, with its own state folder and names
  per project.
- **Teams** with charters, status pages, questions and interfaces.
- **Task checker and boards.** Bad headers, misplaced tasks and unknown dependencies fail the
  check.
- **Reading lists.** Each task names the files it needs, and a check keeps them small.
- **Prerequisite filing** when a task turns out to need another team's work.

## Changed from 1.0

- Files live at `docs/tasks`, `docs/teams` and `docs/skills` instead of one kit folder, because the
  scripts depend on those paths.
- `docs/project.md` replaces `project.md`, and teams move from its table to `docs/teams/teams.yml`.
- Setup uses a script, so every project starts the same way.

To move a 1.0 project, see [upgrading](skills/setup.md#upgrade-a-10-project).

## In this kit

| Path | Contents |
| --- | --- |
| [INSTALL.md](INSTALL.md) | Prerequisites, first setup, optional parts and common problems |
| [docs/](docs/README.md) | The user guide |
| [skills/setup.md](skills/setup.md) | The setup interview |
| [setup/new_project.py](setup/new_project.py) | Creates the files from the answers, and adds optional parts |
| [setup/answers.example.json](setup/answers.example.json) | Example answers |
| `template/` | The files that get copied. `{{...}}` values are filled in by setup |
| `VERSION` | The kit's version |

## Develop and release the kit

This part needs the [repository](https://github.com/CareyB76/AgentTaskManager), not a release package.
The repository also has `tests/`, which sets up an example project and runs its checks, and
`tools/package.py`, which builds the package.

```bash
pip install -r requirements-dev.txt
python -m pytest
```

To release a version:

1. Set the number in `VERSION`, and update the title and the "New in" section of this file.
2. Commit, then build. The script stops if there are uncommitted changes or a test fails:

   ```bash
   python tools/package.py
   ```

   It writes `dist/AgentTaskManager-<version>.zip` and a `.sha256` checksum. `dist/` isn't committed.
3. Once the change is on `main`, publish that commit with the [GitHub CLI](https://cli.github.com):

   ```bash
   gh release create v2.1 dist/AgentTaskManager-2.1.zip dist/AgentTaskManager-2.1.zip.sha256 --target main --title "Agent Task Manager 2.1" --generate-notes
   ```
