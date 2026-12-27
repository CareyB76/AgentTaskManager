# Agent Task Manager 2.0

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

You need Git and Python 3.10 or later, with `pytest` and `pyyaml`. The dispatcher also needs VS Code
with local agent automations, on Windows as written. It has not had a full run yet, so follow its
[test steps](template/docs/skills/automations.md#set-up-the-dispatcher) before relying on it.

To run setup without an agent, copy [the example answers](setup/answers.example.json), edit them and
preview the result. Remove `--dry-run` to create the files:

```bash
python setup/new_project.py --answers answers.json --target ../my-project --dry-run
```

## What you can ask for afterwards

| Say | Result |
| --- | --- |
| "Create a task to ..." | One task, checked for duplicates and missing decisions |
| "Run a Dev Cycle", "Run a `<team>` Dev Cycle" | One task taken to a pull request ready for review |
| "Run a Test Cycle" | An untested pull request checked, or a bench test sheet prepared |
| "Run a Research Cycle" | One idea judged: take now, next, park or reject |
| "Start the `<project>` dispatcher" | Scheduled automations run one after another |

## How the work flows

1. **File** a task with the team that owns the files. An idea of uncertain value goes through a
   Research Cycle first.
2. **Claim** it on the base branch, so two agents never start the same task.
3. **Build** it in a Dev Cycle, which ends with a pull request ready for review.
4. **Test** it: agents check the software, and people run any physical test.
5. **Merge.** A person approves all work. You choose at setup whether agents may merge claims and new
   tasks.

Questions only a person can answer go in the open questions files and hold back the tasks that need
them.

## What setup creates

```text
CLAUDE.md, AGENTS.md            rules agents read first
docs/project.md                 settings: who decides, what agents may merge
docs/Open-Questions.md          decisions waiting for an answer
docs/tasks/<team>/              tasks and generated boards; finished ones in done/
docs/teams/teams.yml            teams, owned paths and task id ranges
docs/teams/<team>/              charter, status, questions and interfaces
docs/skills/                    the workflows
docs/research/                  evidence behind research verdicts
tests/bench/                    sheets and results for physical or hands-on tests
scripts/check.py                all checks in one command
scripts/checks.json             your project's own build and test commands
scripts/tasks, teams, context   task checker, boards, team lookup, reading lists
tests/tooling/                  tests for those scripts
```

## New in 2.0

- **Test Cycle**, with a software check for agents and a bench test for people. A failed bench test
  can't be marked done, so nothing behind it becomes available.
- **Research Cycle.** New ideas are judged before they become build tasks.
- **Automation dispatcher** that runs scheduled workers in turn, with its own state folder and names
  per project.
- **Teams** with charters, status pages, questions and interfaces.
- **Task checker and boards.** Bad headers, misplaced tasks, unknown dependencies and stale boards
  fail the check.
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
| [skills/setup.md](skills/setup.md) | The setup interview |
| [setup/new_project.py](setup/new_project.py) | Creates the files from the answers |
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
   gh release create v2.0 dist/AgentTaskManager-2.0.zip dist/AgentTaskManager-2.0.zip.sha256 --target main --title "Agent Task Manager 2.0" --generate-notes
   ```
