# Project settings

Shared settings for the task system. Change one through a pull request. `scripts/setup.json` keeps the
answers given at setup, which the kit uses to add an optional part; update it when you change one here.

| Setting | Value |
| --- | --- |
| Project | {{project}}: {{purpose}} |
| Label | {{label}}. Starts the name of anything scheduled for this project |
| Repository | {{repository}}, base branch `{{base_branch}}` |
| Decision owner | {{owner}} |
| Approves and merges work | {{approver}} |
| Claim mode | {{claim_mode}} |
| Board updates | {{board_updates}} |
| Agents may merge | {{agents_may_merge}} |
| Stalled after | {{stalled_hours}} hours with no activity on a claim |
| Checks | `python scripts/check.py`; the project's own commands are in `scripts/checks.json` |
| Time zone | {{time_zone}} |
| Optional parts | {{parts}} |
{{#dispatcher}}
| Automations | [Registry](skills/automations.md); none created yet |
{{/dispatcher}}

If "Agents may merge" doesn't include claims, an agent opens the claim pull request and stops until
{{approver}} merges it. Work pull requests always wait for {{approver}}.

"Board updates" is `Pull request` or `Direct commit`. With `Direct commit`,
[update-task-boards](skills/update-task-boards.md) may commit the generated boards, and nothing else,
straight to `{{base_branch}}`. Work never changes a board under either setting.
