---
name: socle-direction-review
description: Hold the project's direction review, where a reviewer without context judges whether the effort goes towards the project's written goal and returns at most three suggestions, with their evidence, that the human keeps or sets aside. Use it when the state says the direction review is due, when a milestone closes, or when the human asks for it, before announcing the next batch.
---

# The direction review

Tracking the backlog says whether tasks move forward, not whether they
serve the project's goal. Work that goes round in circles, a reserve that
grows or an obvious improvement nobody proposes only show when the human
asks. The direction review looks for them at fixed intervals, and judges
the substance too.

## When

- The state says it is due ("direction review due"): at the rhythm of
  `[direction_review] every_batches` in the guardrails, counted in
  batches closed since the last one. It is held when the batch closes,
  before announcing the next one.
- When a milestone closes, and when the human asks for it.

## Who

A fresh reviewer, a subagent without an isolated copy, that leads no
batch: it has no interest in finishing the current one. Its model is the
reviewer's of the `socle-review` skill. It reads and computes; it writes
nothing in the repository.

## Its file

```sh
python3 .socle/socle direction
```

It gives the window (since the last review, or the whole history for the
first one), the files where the project writes its goal, the computed
share of the backlog over the window, the project's own inputs that its
adapters declare (`[[direction_review.inputs]]`), the commands for the
rest, what the reviewer returns, and the value of the journal entry's
`direction-review` field. The reviewer receives the whole file, nothing
else from the conversation. An input that the file says is malformed,
the agent tells the human, who alone can correct the adapter.

## Its instructions

First: "You hold the direction review of this project. The project's
instructions apply; you write nothing in the repository." Then the file,
and:

- **The goal**: what the project wrote about it, in the files the file
  names; the measure of everything else. A project that wrote it nowhere
  first receives this suggestion: write it.
- **Convergence, at the top of the report**: the computed share of the
  file. If backlog openings catch up with closings, that is the first
  suggestion.
- **The question**: does the effort go where the goal is? And each
  suggestion that an earlier review saw set aside (its journal entry, and
  the human's answer): does it still hold, evidence rerun?
- **What it looks at**: where the effort goes by subject (commits, lines,
  batches, costs); loops from one batch to the next (a subject that comes
  back, the fix of a fix); where entries come from, real use or review;
  blind spots: old entries never led, duplicates, frictions the journal
  repeats without an entry, obvious improvements nobody proposes.
- **What it returns**: at most three suggestions, the most useful first,
  each with what it proposes, its evidence (in figures, with the
  identifiers, commits and commands that give it again) and what it would
  change. "Nothing to suggest" is an answer. Then, in a few lines, what it
  looked at without finding anything.
- **Forbidden**: writing in the repository, opening an entry, a
  suggestion without evidence.
- "Economy: read what serves, not whole files; count with commands rather
  than reading."

## What the agent does with it

1. It checks each piece of evidence, rerunning its commands; evidence
   that does not hold drops its suggestion, and it says so.
2. It gives the suggestions to the human in the conversation, each
   understandable on its own (what it is, its evidence, what keeping it
   would change), and asks for each whether to keep it or set it aside.
   Nothing enters the backlog without their agreement.
3. In the journal, a "Direction review" entry: the window, the
   suggestions and their evidence, those dropped at verification, the
   model, the tokens and the cost; on its metadata line, the
   `direction-review` field as the file gives it, from which the state
   counts the batches of the next one: the last closed batch, then those
   before it still open. It is committed and pushed before waiting for the
   answer.
4. The human's answer is recorded in session (`socle-request` skill);
   what they keep enters the backlog, in the batch whose rule applies;
   what they set aside stays in the journal, and the next review judges
   it again.
