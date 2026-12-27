---
name: research-cycle
description: Use for "Run a Research Cycle" - judge one idea (a kind research task) and give {{owner}} a one-page verdict of take now, next, park or reject. Never builds the idea.
---

# Research Cycle

A Research Cycle decides whether an idea should become work. "Run a Research Cycle" is one idea; a
team name narrows it to that team.

## Guards

- Don't build the idea, buy anything, or file build tasks before {{owner}}'s answer.
- At most **three verdicts** may wait for {{owner}}. At three, list them and stop.
- One `take-now` at a time until the current milestone is met; after that the best other verdict
  is `next`.
- Bugs, safety problems and work the milestone needs aren't research. Use [create-task](create-task.md).

## Run

1. Finish verdicts {{owner}} has answered (below).
2. Pick an open `kind: research` task: priority, then the one holding back the most tasks, then the
   lowest id. [Claim it](pick-up-task.md).
3. Search tasks, `done/`, `docs/research/` and pull requests for the same idea. If it was parked or
   rejected, continue only if something it depended on has changed.
4. Judge it, for up to two hours. Check outside facts such as specifications and prices
   against a primary source, with the date.

   | Question | Record |
   | --- | --- |
   | Value | Who gains what, and how anyone would notice |
   | Fit | Match with the goals, the design and the current milestone |
   | Overlap | Existing tasks, designs or code that already do some of it |
   | Cost | Tasks, teams, money and test time |
   | Risk | Safety, licenses, privacy, performance, supply |
   | Delay | What finishes later if this goes ahead |

   If one unknown decides it, propose a single `spike` with a time limit and a pass mark.
5. Score value and fit from 1 (poor) to 5 (strong), and cost, risk and delay from 1 (small) to 5
   (large), each with a reason. The reasons decide, not the total.
6. Give one verdict:

   | `verdict:` | Use when | Must say |
   | --- | --- | --- |
   | `take-now` | Waiting costs more than the work it delays | The task it goes ahead of |
   | `next` | Worth doing after the current milestone | Its rank among the other `next` ideas |
   | `park` | Promising, but something is missing | What would reopen it |
   | `reject` | It conflicts, duplicates, is unsafe or costs too much | The reason, in one sentence |

   Rejecting is a normal result. Don't soften it into `park`.
7. Write one page under **Verdict** in the task: the answer, the scores, the evidence and the titles
   of the tasks you would file. Longer evidence goes in `docs/research/<idea>.md`.
8. Set `status: review` and `verdict:`, run the checks and open a pull request that asks {{owner}} one
   question: agree with this verdict?

## After {{owner}} answers

{{owner}}'s answer is final. Record it with the date, set `status: done` and `done_at`, and move the
file to `done/`. Then:

- **take-now:** file the build tasks the same day at the agreed priority.
- **next:** file nothing yet. Existing build tasks get the milestone task in `depends_on`.
- **park** or **reject:** set tasks that wait on it to `deferred`, or close them. The task checker
  fails if any would become available.

## Report

One line per idea with the verdict, the reason and the pull request, then the verdicts still waiting.
