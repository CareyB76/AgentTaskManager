---
name: triage-open-questions
description: Use to triage newly added open questions - recommend a path, file planning tasks and a planning PR, then mark the question triaged.
---

# Triage open questions

## Scope

- Fetch `{{base_branch}}` and find the new questions there, in [Open-Questions.md](../Open-Questions.md) and each
  team's `open-questions.md`. A question is new if it is active, has no `**Triaged <date>:**` line and has
  no open acknowledgment PR. This also finds questions that a missed run left behind.
- Take up to three per run, lowest number first, unless the caller names the questions or another limit.
- Check for existing tasks and open or merged PRs for the same question. Reuse them and
  finish any missing step rather than duplicating them.
- If there are no new questions, report that and stop without changes.

## For each new question

1. Summarize the decision needed, compare the practical options, recommend one and
   outline the work and validation it needs.
2. File planning tasks with [create-task](create-task.md)'s checks. You may file them
   while the decision is pending; each task's first step is that decision. Open a
   **planning PR** with the recommendation and task links, and leave it open for review.
3. Don't start implementation.
4. Open a separate **acknowledgment-only PR** that adds `**Triaged <date>:**` with a link to the
   planning PR under the question. Leave its `**Active:**` marker, because {{owner}} hasn't answered
   yet. This is the only PR you may merge, and only when the rules in
   [project settings](../project.md), the required checks and the permissions allow it.

## Report

The PR links for each question, any blockers, and how many new questions are left for the next run.
