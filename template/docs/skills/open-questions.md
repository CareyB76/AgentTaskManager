---
name: open-questions
description: Use when reading, adding, answering or archiving decisions that affect tasks.
---

# Open questions

## Where they live

- [Open-Questions.md](../Open-Questions.md): the inbox for new items, questions that several
  teams must decide, and the index.
- `docs/teams/<team>/open-questions.md`: that team's active questions, in full.
- `docs/teams/<team>/archived-questions.md` and
  [Archived-Questions.md](../Archived-Questions.md): resolved ones. Create a team's archive when
  it is first needed.

## Add

Search for the same question first. Use the next number after the highest one anywhere,
archives included. Under `### Q<number>: <title>`, start with `**Active:**` and give what must be
decided, why it matters, the options, a recommendation, `From:` and `Also affects:`. Add a row to
the index, and link the question from each task it blocks. An item without a marker is active.

{{owner}} may add items to the inbox directly. Move a single-team item to its team's file, keeping its
number.

## Resolve

Only {{owner}} answers. In one pull request, change the marker to `**Resolved <date>:**` with the
answer and where it is recorded, update the affected documents and tasks, move the item to the
archive and remove its index row.
