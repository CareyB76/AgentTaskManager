id: TASK-<id>
title: <imperative, specific title>
team: <team id>
status: open
priority: <P0-P3>
kind: <code | docs | design | spike | hardware{{#bench_tests}} | bench{{/bench_tests}}{{#research_cycle}} | research{{/research_cycle}}>
owner:
branch:
depends_on: []
touches: []
context: []
interfaces: []
claimed_at:
done_at:

## Goal

<The problem, who it helps and the intended result. Say what is out of scope.>

## Steps

1. <First step. If it waits on a decision, name the open question.>
2. <The change or deliverable.>
3. <Tests and documentation.>

## Done when

- [ ] <A visible result, proven by a test or a measurement with its unit and limit.>
- [ ] `python scripts/check.py` passes.

## Notes

- <YYYY-MM-DD>: <Why this priority and team; related decisions.>
