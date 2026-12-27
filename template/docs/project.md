# Project settings

Shared settings for the task system. Change one through a pull request.

| Setting | Value |
| --- | --- |
| Project | {{project}}: {{purpose}} |
| Repository | {{repository}}, base branch `{{base_branch}}` |
| Decision owner | {{owner}} |
| Approves and merges work | {{approver}} |
| Claim mode | {{claim_mode}} |
| Agents may merge | {{agents_may_merge}} |
| Stalled after | {{stalled_hours}} hours with no activity on a claim |
| Checks | `python scripts/check.py`; the project's own commands are in `scripts/checks.json` |
| Time zone | {{time_zone}} |
| Automations | [Registry](skills/automations.md); none created yet |

If "Agents may merge" doesn't include claims, an agent opens the claim pull request and stops until
{{approver}} merges it. Work pull requests always wait for {{approver}}.
