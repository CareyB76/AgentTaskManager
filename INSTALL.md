# Install Agent Task Manager

The kit isn't a program you install. You install a few tools, then a setup script copies the task system
into your project.

1. [Install the prerequisites](#1-install-the-prerequisites)
2. [Get the kit](#2-get-the-kit)
3. [Set up your project](#3-set-up-your-project)
4. [Check it](#4-check-it)
5. [Run your first task](#5-run-your-first-task)

Then, only if you chose them: [Test Cycle](#test-cycle), [Research Cycle](#research-cycle),
[Bench tests](#bench-tests) and [Dispatcher](#dispatcher).

## 1. Install the prerequisites

| Needed | For |
| --- | --- |
| Git | Everything |
| Python 3.10 or later | The setup script and the checks |
| `pytest` and `pyyaml` | The checks. Installed in [step 4](#4-check-it) |
| A coding agent that can edit files and run commands, such as Claude Code or GitHub Copilot | Running the cycles |
| A GitHub repository, and a way for the agent to open pull requests, such as the GitHub CLI | Claims and reviews |

The [dispatcher](#dispatcher) also needs VS Code. The other optional parts need nothing more.

### Windows

In PowerShell:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.14 -e
winget install --id GitHub.cli -e
```

Close PowerShell and open it again so it finds the new commands.

### macOS and Linux

Install Git, Python and the [GitHub CLI](https://cli.github.com) with your package manager, for example
`brew install git python gh`. Where this guide says `python`, you may need `python3`.

### Check them

```text
git --version
python --version
gh --version
```

Each prints a version, and Python's must be 3.10 or later. If `python` opens the Microsoft Store or isn't
found, see [common problems](#common-problems). Then sign in to GitHub, and tell Git who you are if you
haven't used it before:

```text
gh auth login
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

## 2. Get the kit

Download `AgentTaskManager-<version>.zip` from
[Releases](https://github.com/CareyB76/AgentTaskManager/releases) and unzip it, or clone the repository.
Keep it **outside** your project. The examples below use `C:\Tools\AgentTaskManager`.

To check the download on Windows, compare this with the `.sha256` file from the same release:

```powershell
Get-FileHash AgentTaskManager-2.1.zip
```

## 3. Set up your project

Your project must be a Git repository. For a new one, run `git init` in its folder first.

### With an agent (recommended)

Open your project in your agent and ask:

```text
Run the setup skill in C:\Tools\AgentTaskManager\skills\setup.md for C:\Repos\my-project.
```

It asks the questions below, shows which files it would create and waits for your approval. It never
overwrites a file, and it doesn't commit or push.

### The questions

| Question | What it decides | If unsure |
| --- | --- | --- |
| Project, purpose, repository, base branch | Names and links in the documents | Base branch `main` |
| Short label | The start of each automation's name, the dispatcher chat's title and the state folder, such as `GS Dev Cycle`. Up to 16 letters and digits, with single spaces or hyphens | Initials. It must differ from your other projects' labels |
| Teams | Who owns which folders. Each team has its own tasks and a range of task ids | One team with the path `*`, ids 1000 to 1999 |
| Who decides, who approves | Who answers open questions and merges work | You, for both |
| How a task is claimed | A pull request that only claims the task, or a direct commit | Pull request. Direct commit is fine if you work alone |
| How board updates are made | Whether the generated task boards are updated by `Pull request` or by `Direct commit` to the base branch | Pull request. You can [change it later](README.md#how-the-task-boards-are-updated) |
| What agents may merge | Nothing, claims, or claims and new tasks. Finished work always waits for a person | Claims. With "nothing", each Dev Cycle waits for you to merge its claim |
| Checks | Your own build and test commands, run before every review | None. Add them later in `scripts/checks.json` |
| Optional parts | [Test Cycle](#test-cycle), [Research Cycle](#research-cycle), [Bench tests](#bench-tests), [Dispatcher](#dispatcher) | Keep the defaults: the first two |
| Conventions | Languages, units, naming and safety rules agents must follow | None. Add them later in `CLAUDE.md` |
| Time zone, and hours before a claim counts as stalled | Dates and schedules, and when an abandoned task can be picked up again | 24 hours |

### Without an agent

Copy `setup/answers.example.json` from the kit to a file outside your project, and edit it. Preview the
result, then run the same command without `--dry-run`:

```powershell
python C:\Tools\AgentTaskManager\setup\new_project.py --answers answers.json --target C:\Repos\my-project --dry-run
```

## 4. Check it

In your project folder:

```text
python -m pip install -r requirements-dev.txt
git add -A
python scripts/check.py
```

The last lines are a table, and every row must say `pass`. Then commit and push the files. Setup leaves
that to you.

## 5. Run your first task

Ask your agent, in your project:

1. "Create a task to ..." and describe something small. It opens a pull request with one task file.
2. Merge that pull request.
3. "Run a Dev Cycle." The agent claims the task, does it and opens a pull request for your review. If
   agents may not merge claims, it stops after the claim. Merge the claim, then ask again.
4. Merge the work, then "Update the task boards." The agent marks the task done and updates the boards. You can [schedule this](template/docs/skills/update-task-boards.md#run-it-on-a-schedule).

[The README](README.md#what-you-can-ask-for-afterwards) lists what else you can ask for, and the
[user guide](docs/README.md) explains how the parts work together.

## Optional parts

### Test Cycle

On by default. No extra tools. Ask "Run a Test Cycle", and the agent merges an untested pull request with
the latest base branch in a temporary worktree, runs the checks and comments the result. It runs the pull
request's code, so it only takes branches of your own repository.

### Research Cycle

On by default. No extra tools. File an idea as a task of kind `research`, then ask "Run a Research
Cycle". You get a one-page verdict (take now, next, park or reject) to agree or disagree with. Nothing is
built until you answer.

### Bench tests

Off by default. No extra tools. Choose it if people test something physical or hands-on. File the test as
a task of kind `bench`, then ask "Prepare the bench test for TASK-n". The agent writes the sheet in
`tests/bench/`; you run the test and give it the measurements. Work that depends on the test stays
blocked until it passes.

### Dispatcher

Off by default. **It has not had a full run yet**, so don't skip its test. It launches scheduled cycles one
after another from a chat in VS Code. It stops when VS Code or the computer does.

It needs Windows as written, because it keeps its state under `%LOCALAPPDATA%`, and VS Code with Copilot:

```powershell
winget install --id Microsoft.VisualStudioCode -e
```

1. Run each cycle once by hand first, and fix whatever stops it.
2. In the VS Code Agents window, check that **Automations** is in the sidebar. If not, turn on the setting
   `chat.automations.enabled`. VS Code's
   [automations guide](https://code.visualstudio.com/docs/agents/run/automations) explains the form.
3. In your project, open `docs/skills/automations.md` and follow **Set up the dispatcher**. It lists the
   automations to create, their prompts and a test with two temporary ones. The agent first checks that
   none of the names is taken, and stops if one is.
4. Start it only once that test passes.

### Add a part later

Commit your work first, then name the part: `test_cycle`, `research_cycle`, `bench_tests` or
`dispatcher`. Preview, then run it without `--dry-run`:

```powershell
python C:\Tools\AgentTaskManager\setup\new_project.py --add bench_tests --target C:\Repos\my-project --dry-run
```

It creates the part's files and adds its lines to shared files such as `CLAUDE.md`, keeping your own
edits. If you changed the same lines, it leaves that file alone and prints the change for you to make.
Run `python scripts/check.py` afterwards. There is no command to remove a part.

## Common problems

| Problem | Fix |
| --- | --- |
| `python` opens the Microsoft Store | Open **Manage app execution aliases** from Start and turn off the **App Installer** entries for Python. Open a new PowerShell |
| `python`, `git` or `gh` isn't recognized | Open a new PowerShell. If that doesn't help, install it again with the command in step 1 |
| `No module named pytest` or `yaml` | Run `python -m pip install -r requirements-dev.txt` in your project, with the same `python` |
| `externally-managed-environment` on macOS or Linux | Run `python3 -m venv .venv`, then `source .venv/bin/activate`, and install again. `.venv/` is already ignored by Git |
| "not the root of a Git repository" | Point `--target` at the folder that contains `.git`, or run `git init` there |
| "give one team the path" `*` | Add `"*"` to one team's `paths`, so every file has an owner |
| Setup lists files as skipped | They already existed and weren't changed. Ask your agent to show what the kit's version would add |
| "boards change only in a board update" | Your branch changed a generated board. Run the `git checkout` command in the message, and commit only the task files |
| The boards don't show a merged change | Ask your agent to "Update the task boards", and merge the pull request it opens |
| "needs an optional part this project doesn't have" | [Add the part](#add-a-part-later), or change the task's `kind` |
| "already set up with other parts" | Use `--add` instead of `--answers` |
| "label: this project is already set up with" | Use the label in the project's `scripts/setup.json`. If it has none, leave `label` out of your answers |
| "wasn't set up by this version of the kit" | `--add` needs the `scripts/setup.json` that setup creates. Without it, add the part by hand from `template/` |

Moving from an earlier version? See upgrading [from 2.0](skills/setup.md#upgrade-a-20-project) or
[from 1.0](skills/setup.md#upgrade-a-10-project).
