---
name: test-cycle
description: Use for "Run a Test Cycle" - check pull requests nobody has tested yet and comment the result. Never changes product code or merges.
---

# Test Cycle

An agent checks a pull request that has not been tested yet. "Run a Test Cycle" takes one, and "Run N
Test Cycles" takes up to N.
{{#bench_tests}}
Tests that a person runs are in [bench-test](bench-test.md).
{{/bench_tests}}

## Guards

- Never change product code, tests or limits, and never merge.
- Only test pull requests from branches of this repository. Checking one runs its code.

## Steps

1. Find the open pull requests whose latest commit has no comment starting
   `Test Cycle: <commit>`. Take the oldest.
2. In a separate worktree, check out the latest `{{base_branch}}` and merge that commit without committing or
   pushing. A conflict goes to [resolve-pr-conflicts](resolve-pr-conflicts.md).
3. Run `python scripts/check.py`.
4. Comment on the pull request, starting with `Test Cycle: <full commit id>`, then pass or fail, the
   result table and the first failing output. A new commit needs a new check.
5. Remove the worktree.

If the check could not run, say why. That is neither a pass nor a fail.

## Report

One line per pull request with its link and result, then what still waits.
