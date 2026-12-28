---
name: create-task
description: Use when asked to create or file a task. Analyze the request, check existing work, resolve questions, then open a task-only pull request.
---

# Create a task

Creating a task doesn't claim it or approve the work.

## 1. Analyze

- Fetch `{{base_branch}}`. Read the open questions, and find the owning team with
  `python scripts/teams/teams.py owner PATH`.
- State the problem, the result, what is out of scope and measurable acceptance criteria. Give
  physical results a unit and a limit.
- Check the relevant sections of the project's design and test documents. Note conflicts.
- Search tasks, `done/` folders and pull requests for the same work. If a task covers it, report
  that task instead.

{{#research_cycle}}
**A new idea starts as one `kind: research` task**, with no build tasks. File build tasks directly
only for a bug, a safety problem, work the current milestone needs, a follow-up to approved work,
or something {{owner}} says to build now.

{{/research_cycle}}
## 2. Resolve what is missing

If the requirements, limits or a needed decision are unclear, stop. Record the gap with
[open-questions](open-questions.md) and ask {{owner}} one question at a time. Don't invent a decision
or file a placeholder. In an unattended run, report the questions and stop.

## 3. Set team, kind, priority and dependencies

- Take the next free id in the team's block; check open pull requests too.
- Choose the [kind](../tasks/README.md#kinds) and explain the priority. Not everything is `P0`.
- Physical work is its own task: `hardware` to build{{#bench_tests}}, `bench` to test{{/bench_tests}}.
- List only real prerequisites in `depends_on`. Work that must wait for a milestone or safety gate
  depends on that gate's {{#bench_tests}}`bench` {{/bench_tests}}task. If it isn't filed, file it first.
- Split work that belongs to another team into a task for that team.

## 4. Write and publish

- On a branch from `{{base_branch}}`, copy [Task-Template.md](../tasks/Task-Template.md) into
  `docs/tasks/<team>/`. Note the duplicate check and the reasons for the priority.
- Run `python scripts/check.py`. Commit the task file, not the [boards](../tasks/README.md#boards).
- Open a task-only pull request. Merge it only if [project settings](../project.md) allow it.
- Report the task id, the pull request and any blockers.
