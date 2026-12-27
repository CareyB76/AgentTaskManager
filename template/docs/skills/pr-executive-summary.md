---
name: pr-executive-summary
description: Prepare an append-only summary of PR activity, blockers, and optional CI usage.
---

# PR executive summary

1. Use a UTC window from the last published report, or a configured initial lookback. List open PRs including drafts, and PRs merged or closed during the window. If PR data is incomplete, stop without publishing or advancing the window.
2. Explain what work contributes and where decisions are needed, grouping related changes. Label draft, open, merged, and closed without merge accurately. Link every cited PR.
3. If CI usage is available, compare like-for-like windows and distinguish estimated runner minutes from actual billed costs. Highlight unusual spend and acknowledge deliberate savings. Say when usage data is unavailable.
4. Produce a new dated report; never overwrite a prior one. Verify the window and links. If publication is authorized, use a report-only PR and the project's review gates.
