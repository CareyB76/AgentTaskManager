# Add your own skill

Add a skill when you keep giving an agent the same instructions. This page uses a skill that updates
dependencies as its example.

## Write the skill

1. Create `docs/skills/<name>.md` in your project. Use lowercase words with hyphens.
2. Start from this example:

   ```markdown
   ---
   name: update-dependencies
   description: Use for "Update the dependencies" - open one pull request with safe minor updates.
   ---

   # Update dependencies

   ## Guards

   - Never merge. Never update a major version; report it instead.
   - Keep one update open at a time. If a pull request from a `chore/update-dependencies-` branch is open,
     report it and stop.

   ## Steps

   1. Fetch the base branch and list the outdated packages.
   2. If there is no minor or patch update, say there is no work and stop.
   3. On a branch `chore/update-dependencies-<date>`, update them and run `python scripts/check.py`.
   4. If a check fails, leave out the update that caused it and report it.
   5. Follow [branch-and-commit](branch-and-commit.md) and open the pull request.

   ## Report

   The pull request, the packages updated, and any left out with the reason.
   ```

3. Add a row to the table under "Tasks and cycles" in `CLAUDE.md`, so agents can find it:

   ```markdown
   | "Update the dependencies" | [update-dependencies](docs/skills/update-dependencies.md) |
   ```

4. Run `python scripts/check.py`, and merge both files in one pull request.
5. Say "Update the dependencies" and see whether the result is what you wanted.

## What makes a skill work unattended

On a schedule, nobody is there to answer a question or notice a mistake. Before you schedule a skill, check
that it says:

- **What it must never do**, such as merge, delete or change files outside its job.
- **When there is nothing to do**, so it stops without opening an empty pull request.
- **What to do if its last pull request is still open.** Otherwise each run can open another.
- **When to stop and report** instead of guessing.
- **What it reports**, including what it left out.

Every run starts fresh. If a skill works on "what is new since last time", say how it finds that point, for
example from the date of its last pull request.

## Add it to the dispatcher

You need a working [dispatcher](dispatcher.md) and a skill that has run once by hand. If you don't use the
dispatcher, create an automation with its own schedule instead.

1. **Test it.** Stop the dispatcher. Check that VS Code has no automation with either name used below; `<label>` is
   the one in `docs/project.md`. In VS Code, create an automation named
   `TEMP <label> Dependency Updates` with no schedule. Copy the worker prompt from
   `docs/skills/automations.md`, fill in the skill and status file, and make two changes for the test: use the
   `dispatcher-smoke-test` folder instead of `automation-status`, and "test mode" instead of "managed mode".
   Then send the test prompt from the same file with only this automation's name in place of the two there.

   The test does the skill's real work, so expect a real pull request. It passes if the job records a final
   status and the dispatcher reports it.

2. **Create the real automation.** Name it `<label> Dependency Updates`, use the same settings as your other
   workers, and keep its schedule **disabled**. Copy the worker prompt again, this time without the test
   changes.

3. **Add the row** to the table in `docs/skills/automations.md`, in a pull request:

   ```markdown
   | <label> Dependency Updates | daily 02:00 | [update-dependencies](update-dependencies.md) | `dependency-updates.json` | 1 h | main | nothing |
   ```

   - The name must match the automation exactly.
   - The status file must be one that no other row uses.
   - Use the `main` lane, so it never runs beside another job that changes files.
   - Its position matters only when another job became due at the same time. The higher row goes first.

4. **Restart.** After the pull request merges, update the dispatcher's checkout and send the start prompt. Then
   delete the `TEMP` automation.

Create the automation before you restart. The dispatcher stops if a row has no matching automation.

## If it doesn't run

| What you see | Likely cause |
| --- | --- |
| The dispatcher stops at the start and reports a mismatch | The row and the automation have different names, or two automations share the name |
| The run ends without doing any work | The prompt names a different status file or state folder from the dispatcher's |
| The job is reported as `abandoned` | The prompt is missing the handoff text, so the job never recorded a result |
| The job runs twice | The automation's own schedule is still on in VS Code |
| The job is always late | It waits for the running job and for jobs that were due before it. Run the longest or most frequent ones less often |
