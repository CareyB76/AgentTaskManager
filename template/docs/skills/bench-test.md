---
name: bench-test
description: Use for "Prepare the bench test for TASK-n" or to record its results - write the sheet a person follows, then record what they measured.
---

# Bench test

A person runs a bench test: anything physical or hands-on, such as hardware, print quality or a trial
with real users. An agent prepares the sheet and records the results.

## Guards

- Never report a measurement that no person took. Never operate physical equipment.
- Never change product code, tests or limits, and never merge.

## Prepare

1. Claim the `bench` task and confirm that every dependency is done. If the test can cause harm,
   the safety gates must be among them. If not, stop.
2. Write the sheet from [the template](../../tests/bench/README.md): setup, steps, when to stop and
   pass limits. Take the limits from the task or the test plan. If there is no
   agreed limit, ask {{owner}} before the test, not after.
3. Open a pull request with the sheet and tell {{owner}} it is ready to run.

## Record

1. Copy {{owner}}'s measurements into the sheet as given, with the date, units and the version tested.
   Keep failed and repeated runs. Attach photos or logs if there are any.
2. Work out the result against the agreed limits and show the calculation.
3. On a pass, set `result: pass` and move the task to `review`. On a fail, set `result: fail` and
   `status: blocked`, explain it in Notes, and propose the fix as a new task.
4. {{owner}} approves the result. Only then does a gate open.

## Report

The task, its sheet and result, then what {{owner}} has to run.
