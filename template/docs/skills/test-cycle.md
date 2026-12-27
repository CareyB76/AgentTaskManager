---
name: test-cycle
description: Use for "Run a Test Cycle" or "Prepare the bench test for TASK-n" - check untested pull requests, prepare bench test sheets and record measurements. Never changes product code or merges.
---

# Test Cycle

There are two kinds of test. An agent runs the **software check**. A person runs the **bench test**,
with a sheet the agent prepares: anything physical or hands-on, such as hardware, print quality or a
trial with real users. A software-only project can ignore bench tests.

"Run a Test Cycle" takes one item: an untested pull request if there is one, otherwise the next
bench task whose dependencies are done. "Run N Test Cycles" takes up to N.

## Guards

- Never change product code, tests or limits, and never merge.
- Only test pull requests from branches of this repository. Checking one runs its code.
- Never report a measurement that no person took. Never operate physical equipment.

## Software check

1. Find the open pull requests whose latest commit has no comment starting
   `Test Cycle: <commit>`. Take the oldest.
2. In a separate worktree, check out the latest `{{base_branch}}` and merge that commit without committing or
   pushing. A conflict goes to [resolve-pr-conflicts](resolve-pr-conflicts.md).
3. Run `python scripts/check.py`.
4. Comment on the pull request, starting with `Test Cycle: <full commit id>`, then pass or fail, the
   result table and the first failing output. A new commit needs a new check.
5. Remove the worktree.

If the check could not run, say why. That is neither a pass nor a fail.

## Bench test

**Prepare**

1. Claim the `bench` task and confirm that every dependency is done. If the test can cause harm,
   the safety gates must be among them. If not, stop.
2. Write the sheet from [the template](../../tests/bench/README.md): setup, steps, when to stop and
   pass limits. Take the limits from the task or the test plan. If there is no
   agreed limit, ask {{owner}} before the test, not after.
3. Open a pull request with the sheet and tell {{owner}} it is ready to run.

**Record**

1. Copy {{owner}}'s measurements into the sheet as given, with the date, units and the version tested.
   Keep failed and repeated runs. Attach photos or logs if there are any.
2. Work out the result against the agreed limits and show the calculation.
3. On a pass, set `result: pass` and move the task to `review`. On a fail, set `result: fail` and
   `status: blocked`, explain it in Notes, and propose the fix as a new task.
4. {{owner}} approves the result. Only then does a gate open.

## Report

One line per item with its link and result, then what still waits, and what {{owner}} has to run.
