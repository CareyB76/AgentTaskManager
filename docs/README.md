# User guide

For people using Agent Task Manager in a project. To set a project up, start with
[INSTALL.md](../INSTALL.md).

| Page | Read it to |
| --- | --- |
| This page | See how the parts fit together and choose your settings |
| [Skills](skills.md) | Find what each skill does, when to use it and what to say |
| [Task boards](task-boards.md) | Decide when and how the boards are updated |
| [Dispatcher and `automations.md`](dispatcher.md) | Run skills on a schedule, and change, stop or restart them |
| [Add your own skill](add-a-skill.md) | Write a skill and add it to the dispatcher |

The guide describes a project as setup creates it. Links to `template/` open the kit's copy of a file, where
values such as `{{owner}}` aren't filled in yet. The same file in your project, without `template/` in its
path, has your values and any changes you made, so follow that one.

## How the parts fit together

| Part | What it is | Where it lives in your project |
| --- | --- | --- |
| Task | One file that describes one piece of work | `docs/tasks/<team>/` |
| Board | A generated list of a team's tasks | `docs/tasks/README.md` and `docs/tasks/<team>/README.md` |
| Skill | Instructions an agent follows for one kind of job | `docs/skills/` |
| Cycle | One run of a larger skill, such as one task built by the Dev Cycle | |
| Settings | Who decides, and what agents may merge | `docs/project.md` |
| Automation | A saved prompt in VS Code that runs a skill, with or without a schedule | VS Code; listed in `docs/skills/automations.md` |
| Dispatcher | A chat that launches the automations one after another | `docs/skills/automation-dispatcher.md` |

You ask for a skill in plain words. The agent reads `CLAUDE.md`, finds the matching skill in its table and
follows it. The dispatcher does the same job on a schedule: it launches an automation, and that automation
runs the skill.

## From idea to finished task

1. **You say "Create a task to ..."** The agent checks for duplicates and opens a pull request with the task
   file. If the idea might not be worth doing, it files a `research` task for a Research Cycle instead.
2. **You merge the task**, unless your settings let agents do it.
3. **You say "Run a Dev Cycle".** The agent claims the task, builds it and opens a pull request. The task's
   status is now `review`.
4. **You say "Run a Test Cycle"**, if you chose that part. An agent checks the pull request and comments the
   result.
5. **You review and merge the work.** Agents never merge it.
6. **You say "Update the task boards".** The agent marks the task `done` and rebuilds the boards.

Merging in step 5 doesn't mark the task done. Until step 6 it stays in `review`, and tasks that depend on it
stay unavailable.

## Choose your settings

Setup asks for these, and `docs/project.md` holds them. To change one, edit it there, change the matching
answer in `scripts/setup.json`, and merge the pull request.

| Setting | Choose | When |
| --- | --- | --- |
| Claim mode | Claim-only pull request | Several people or agents work in the project |
| | Direct commit | You work alone |
| Agents may merge | Nothing | You want to approve every start. Each Dev Cycle stops until you merge its claim |
| | Claims | Most projects, and any project that schedules Dev Cycles |
| | Claims and new tasks | You trust agents to add to the backlog without a review |
| Board updates | `Pull request` or `Direct commit` | See [Task boards](task-boards.md#choose-how-updates-are-made) |

## Start by hand, then schedule

Run each skill by hand until you trust what it does. Then schedule the ones you keep asking for:

- **One or two jobs:** give each its own automation and schedule. You don't need the dispatcher.
- **Several jobs that shouldn't overlap:** use the [dispatcher](dispatcher.md), which runs them in turn.
