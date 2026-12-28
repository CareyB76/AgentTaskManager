# CLAUDE.md: {{project}} rules

{{purpose}}. The [teams](docs/teams/README.md) own the
repository by path; `python scripts/teams/teams.py owner PATH` names a path's team. Settings
(who decides, what agents may merge) are in [docs/project.md](docs/project.md).

## Start here: load only what the task needs

1. **Open questions first, every session:** [docs/Open-Questions.md](docs/Open-Questions.md)
   and your team's `open-questions.md`. Raise any that affect the work with {{owner}}.
2. **Your team:** `docs/teams/<team>/README.md` and `status.md`, and the current board from
   `python scripts/tasks/boards.py --show <team>`.
3. **Your task:** the task file and what its `context:` names.
   `python scripts/context/context.py show TASK-<id>` lists it all with sizes.
4. **Other teams:** only the `interfaces.md` of teams named in the task's `interfaces:`.
5. **Anything else on demand:** search, then read the section you need. Skip `done/` folders
   and archives unless something cites them.

If you needed a file the task didn't list, add it to `context:`. When you stop, add a short
Notes entry to the task: what changed, what is left, gotchas.

## Tasks and cycles

Tasks are files in `docs/tasks/<team>/`; the format is in
[docs/tasks/README.md](docs/tasks/README.md). Read the matching skill before you start:

| Request | Skill |
| --- | --- |
| "Create a task" | [create-task](docs/skills/create-task.md) |
| "Run a Dev Cycle", "Run N Dev Cycles", "Run a `<team>` Dev Cycle" | [dev-cycle](docs/skills/dev-cycle.md) |
{{#test_cycle}}
| "Run a Test Cycle" | [test-cycle](docs/skills/test-cycle.md) |
{{/test_cycle}}
{{#bench_tests}}
| "Prepare the bench test for TASK-n" | [bench-test](docs/skills/bench-test.md) |
{{/bench_tests}}
{{#research_cycle}}
| "Run a Research Cycle" | [research-cycle](docs/skills/research-cycle.md) |
{{/research_cycle}}
| "Update the task boards" after work merges | [update-task-boards](docs/skills/update-task-boards.md) |
| Picking up, claiming or closing a task | [pick-up-task](docs/skills/pick-up-task.md) |
| Questions and decisions | [open-questions](docs/skills/open-questions.md), [triage](docs/skills/triage-open-questions.md) |
| Branches, commits and pull requests | [branch-and-commit](docs/skills/branch-and-commit.md) |
| Pull request upkeep | [feedback](docs/skills/address-pr-feedback.md), [conflicts](docs/skills/resolve-pr-conflicts.md), [merged reviews](docs/skills/review-merged-prs.md), [summary](docs/skills/pr-executive-summary.md), [worktrees](docs/skills/worktree-hygiene.md) |
{{#dispatcher}}
| "Start the {{project}} dispatcher" | [automation-dispatcher](docs/skills/automation-dispatcher.md) |
{{/dispatcher}}

- **Claim before work.** The claim is on `{{base_branch}}` before the work starts.
- **Work pull requests wait for {{owner}}.** Never merge one. What else agents may merge is in
  [docs/project.md](docs/project.md).
- **Stay in your team's paths** and the task's `touches:`. For anything else, file a task with
  the owning team and add it to `depends_on`.
- **Shared contracts** have one owning team. Change one only together with its documentation and
  tests.
- **People run physical tests.** Never report a measurement that no person took.

## Conventions

{{conventions}}

## Git

- Every change goes through a pull request, except claims and board updates if
  [settings](docs/project.md) allow a direct commit. `{{base_branch}}` must always work. Never force-push `{{base_branch}}`.
- Run `python scripts/check.py` before each pull request and paste the result into it.
- Never commit the generated [task boards](docs/tasks/README.md#boards) with your work.
- Commit messages: imperative, first line under 72 characters. Agents add their
  `Co-Authored-By:` trailer.
- Never commit secrets, logs or build output.
