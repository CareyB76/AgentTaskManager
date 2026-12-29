---
name: setup
description: Use to set up Agent Task Manager 2.1 in a new or existing project - ask the setup questions, create the files with the setup script and check them.
---

# Set up Agent Task Manager

The kit is the folder above this file. Don't change it.

## Never

- Guess an answer. If nobody can answer, report what is missing and stop.
- Overwrite a file. The script skips files that exist; merge those by hand after showing the
  difference.
- Write passwords or tokens anywhere.
- Commit, push, merge or create an automation unless the person asks for that step.

## 1. Look at the project

Find the Git remote, base branch, folders, build and test commands, and any existing `CLAUDE.md`,
`AGENTS.md`, `docs/tasks`, `docs/teams`, `scripts` or pull request template. If there is a design or
concept document, read it and suggest teams from it.

## 2. Ask

Ask a few related questions at a time, each with a recommended answer from step 1.

1. **Project:** name, one-line purpose, repository and base branch. Also a **short label**, such as `GS` for
   Garden Sensors: up to 16 letters and digits, with single spaces or hyphens. It starts the name of every
   automation, the dispatcher chat and the state folder, so it must differ from every other project's on the
   computer. Suggest one. If you can list the VS Code automations, check that no name starts with it;
   otherwise ask the person to look.
2. **Teams:** which parts of the work need separate owners? Start with one to five. Each needs an id,
   a name, a mission, its paths, other names for it and an id range such as 1000-1999. Give one team
   the path `*` so every file has an owner.
3. **People:** who answers open questions, and who approves and merges work?
4. **Claims and merges:** claim by pull request, or by direct commit (fine for one person working
   alone)? What may agents merge after checks pass: nothing, claims, or claims and new tasks? With
   "nothing", each Dev Cycle waits for a person to merge its claim. How do updates to the generated task
   boards reach the base branch: `Pull request` (default) or `Direct commit`? A direct commit holds only
   boards and needs a base branch that accepts pushes. Neither causes conflicts between tasks.
5. **Checks:** which commands must pass before review?
6. **Optional parts:** which of these does the project need? Recommend from step 1, and say that any of
   them can be added later.

   | Part | Default | Recommend when |
   | --- | --- | --- |
   | `test_cycle` | on | Agents should check each other's pull requests |
   | `research_cycle` | on | New ideas should be judged before they become work |
   | `bench_tests` | off | People test something physical or hands-on |
   | `dispatcher` | off | Cycles should run on a schedule. Needs VS Code on Windows, and has not had a full run yet |
7. **Conventions:** languages, units, naming and safety rules agents must follow, and
   whether commits by agents are authored as a person, with an agent credit line, or as the agent.
8. **Time zone**, and the hours without activity before a claim counts as stalled (default 24).

Recommend no automations until each cycle has run once by hand.

## 3. Confirm

Write the answers to a JSON file outside the project, in the shape of
[answers.example.json](../setup/answers.example.json). Preview the result and show it:

```bash
python <kit>/setup/new_project.py --answers answers.json --target <project> --dry-run
```

Wait for approval.

## 4. Create and check

Run the same command without `--dry-run`. It creates missing files and folders and lists the ones it
skipped. For each skipped file, show what the kit version would add and ask before merging it in.

Then, in the project:

```bash
pip install -r requirements-dev.txt
git add -A
python scripts/check.py
```

Every check must pass. "Every tracked file has an owner" fails if no team owns a path; fix
`docs/teams/teams.yml`.

## 5. Hand over

List the files created, skipped and merged. Suggest filing one task and running one Dev Cycle by hand.
If the project has the dispatcher, its setup steps are in the project's `docs/skills/automations.md`.

## Add an optional part later

Commit first, so the change is easy to review. Preview it, show it and wait for approval, then run it
without `--dry-run`:

```bash
python <kit>/setup/new_project.py --add dispatcher --target <project> --dry-run
```

It creates the part's files and merges its lines into shared files such as `CLAUDE.md`, keeping the
project's own edits. If the project changed the same lines, the script leaves that file alone, prints
the change and exits with an error; make that change by hand. Then run `python scripts/check.py`.

## Upgrade a 2.0 project

Version 2.1 stops pull requests from conflicting on the task boards. On a new branch in the project:

1. If the project has no `scripts/setup.json`, it was set up before the kit saved its answers. Write that file in
   the shape of [answers.example.json](../setup/answers.example.json), and ask the person to confirm it:
   - teams from `docs/teams/teams.yml`, checks from `scripts/checks.json`, conventions from `CLAUDE.md` and the
     rest from `docs/project.md`. Leave out `label` and `board_updates` for now;
   - `test_cycle`, `research_cycle` and `dispatcher` are true if `docs/skills/` has `test-cycle.md`,
     `research-cycle.md` and `automation-dispatcher.md`. `bench_tests` is true if `tests/bench/` exists.
2. Settle the label. If `docs/skills/automations.md` lists automations that have been created, or VS Code has any
   for this project, **don't add one**: the project keeps its full name. If there are none, ask for a
   [short label](#2-ask) and add `"label"` to `scripts/setup.json`. If you can't tell, ask the person.
3. Set up a scratch repository from the project's own answers, so its values are filled in: run `git init`
   in an empty folder outside the project, then
   `python <kit>/setup/new_project.py --answers <project>/scripts/setup.json --target <scratch>`.
4. Copy these from the scratch repository, showing the difference first if the project changed them:
   `docs/skills/update-task-boards.md`, `docs/skills/triage-open-questions.md`, if it has the dispatcher
   `docs/skills/automation-dispatcher.md`, `scripts/check.py`, `scripts/tasks/boards.py`,
   `scripts/tasks/taskfile.py`, `scripts/tasks/publish_boards.py`, `scripts/context/context.py`,
   `tests/tooling/test_task_boards.py` and `tests/tooling/test_publish_boards.py`.
   If you wrote `scripts/setup.json` in step 1, other files may be out of date too. Compare the rest of
   `docs/skills/`, `scripts/`, `tests/tooling/` and `tests/bench/README.md`, add what is missing, and show the other differences
   before taking them. Leave out `scripts/setup.json` and `scripts/checks.json`.
5. Merge the board instructions into the project's `CLAUDE.md`, `docs/project.md`, `docs/tasks/README.md` (not its generated
   table) and, in `docs/skills/`, `create-task.md`, `dev-cycle.md`, `pick-up-task.md`,
   `resolve-pr-conflicts.md`, `worktree-hygiene.md` and, if it has it, `automations.md`, which also gains the name
   check and, with a new label, the new names and state folder. Keep the project's own edits.
6. Ask whether board updates may be committed directly. If so, set "Board updates" to `Direct commit` in
   `docs/project.md` and add `"board_updates": "Direct commit"` to `scripts/setup.json`.
7. Run `python scripts/check.py` and open a pull request.

Pull requests that were already open may conflict on a board once more. Take the base's version.

## Upgrade a 1.0 project

1. Run steps 1 to 4 with the teams and settings from the old `project.md`.
2. `git mv` each task from the old `tasks/<team>/` folder to `docs/tasks/<team>/`, keeping `done/`.
   Task ids must be inside the team's id range.
3. Move open and archived questions to the new files, keeping their numbers.
4. Run `python scripts/tasks/boards.py`, then `python scripts/check.py`. Fix what it reports; active
   `code` tasks need a `context:` list.
5. Remove the old kit folder once the person agrees, and point local agent instructions at
   `CLAUDE.md`.
