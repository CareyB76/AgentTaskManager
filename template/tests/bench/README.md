# Bench tests

Physical or hands-on tests that a person runs. An agent prepares the sheet and records the
results; see [test-cycle](../../docs/skills/test-cycle.md#bench-test).

Name each sheet `TASK-<id>-<short-name>.md` after its bench task. A repeat adds a dated
results section and keeps the earlier ones.

## Sheet template

```markdown
# <What is tested>

Task: TASK-<id>. Safety gates passed: TASK-<id>, ... or none needed.

## Setup

Version or commit tested, tools and instruments.

## Before you start

- [ ] <Safety check, such as emergency stop tested>
- [ ] <Area or environment ready>

## Steps

1. ...

Stop if: <conditions>.

## Pass when

<measurable limits, agreed before the test>

## Results: <YYYY-MM-DD>

| Run | Measured | Unit | Note |
| --- | --- | --- | --- |

Result: pass | fail. Measured by: <name>.
```
