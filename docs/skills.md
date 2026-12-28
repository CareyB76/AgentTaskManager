# Skills

A skill is a Markdown file in your project's `docs/skills/` folder. It tells an agent when to use it, the steps
to follow, what it must never do and what to report.

To run one, open your project in your agent and say what you want. The phrases below are examples, not
commands. If the agent doesn't pick the right skill, name the file: "Follow `docs/skills/dev-cycle.md`".

To change what a skill does, edit its file in a pull request. Automations run the same file, so they follow
the change too.

## Everyday work

| Skill | Say | What you get |
| --- | --- | --- |
| [create-task](../template/docs/skills/create-task.md) | "Create a task to ..." | A pull request with one task. If something is undecided, a question instead |
| [dev-cycle](../template/docs/skills/dev-cycle.md) | "Run a Dev Cycle", "Run 3 Dev Cycles", "Run a `<team>` Dev Cycle" | One task claimed, built and checked, with a pull request for you to review |
| [update-task-boards](../template/docs/skills/update-task-boards.md) | "Update the task boards" | Merged tasks marked done and the boards rebuilt. See [Task boards](task-boards.md) |
| [open-questions](../template/docs/skills/open-questions.md) | "Add an open question about ...", "The answer to Q12 is ..." | A decision recorded, or an answer applied to the tasks it affects |

A Dev Cycle picks the task itself: the highest priority that is unclaimed, has every dependency done and isn't
waiting for a question. If it finds that another team's work is needed first, it files that task and stops.

## Optional cycles

You have these only if you chose the part at setup. You can [add one later](../INSTALL.md#add-a-part-later).

| Skill | Say | What you get |
| --- | --- | --- |
| [test-cycle](../template/docs/skills/test-cycle.md) | "Run a Test Cycle", "Run 3 Test Cycles" | A comment on an untested pull request with the check result. It never fixes anything |
| [research-cycle](../template/docs/skills/research-cycle.md) | "Run a Research Cycle" | A one-page verdict on one idea: take now, next, park or reject. Nothing is built until you answer |
| [bench-test](../template/docs/skills/bench-test.md) | "Prepare the bench test for TASK-n", "Record the results for TASK-n: ..." | A test sheet for a person to follow, then their results recorded against the limits |
| [automation-dispatcher](../template/docs/skills/automation-dispatcher.md) | "Start the `<project>` dispatcher" | Scheduled skills run in turn. See [Dispatcher](dispatcher.md) |

## Pull request upkeep

None of these merges a work pull request.

| Skill | Say | What you get |
| --- | --- | --- |
| [address-pr-feedback](../template/docs/skills/address-pr-feedback.md) | "Address the feedback on PR 12" | Review comments and failures the pull request caused, fixed on its branch |
| [resolve-pr-conflicts](../template/docs/skills/resolve-pr-conflicts.md) | "Resolve the conflicts on PR 12" | The base branch merged into the pull request. Unclear conflicts are left for you. Drafts are skipped |
| [review-merged-prs](../template/docs/skills/review-merged-prs.md) | "Review the pull requests merged in the last 24 hours" | Follow-up tasks for real problems, not fixes |
| [pr-executive-summary](../template/docs/skills/pr-executive-summary.md) | "Summarize pull request activity since Monday" | A dated report of what changed and where you need to decide |

## Housekeeping

| Skill | Say | What you get |
| --- | --- | --- |
| [triage-open-questions](../template/docs/skills/triage-open-questions.md) | "Triage the open questions", "Triage Q12" | A recommendation and planning tasks for each question that isn't marked triaged yet, up to three at a time. You still give the answer |
| [worktree-hygiene](../template/docs/skills/worktree-hygiene.md) | "Check for old worktrees" | A list of worktrees that are safe to remove and claims that look abandoned. It removes only what you approve |

## Skills the others use

You rarely ask for these. Other skills follow them.

| Skill | What it covers |
| --- | --- |
| [pick-up-task](../template/docs/skills/pick-up-task.md) | Choosing, claiming and handing over a task |
| [branch-and-commit](../template/docs/skills/branch-and-commit.md) | Branches, commits, checks and the pull request template |

To write one of your own, see [Add your own skill](add-a-skill.md).
