---
name: socle-request
description: Write a request for a human decision, relay the human's answer, or record a decision taken in session. Use when a decision belongs to the human (autonomy policy, points 1 to 4, 7 and 8), when they answer a request, when they settle a question in the conversation, or when a word of theirs holds beyond the turn.
---

# Requests for a human decision

A request stands on its own. The human
answers in the conversation; the agent records their answer word for word,
never choosing it.

## Writing a request

1. `python3 .socle/socle new request "<decision>"` lays out the skeleton,
   gives the identifier, and prints the contract the lint will judge.
2. Fill in the eight fields in one go, all the sections at once: the
   hook judges the whole request at each write, and refuses one where
   a section keeps the template.
   - **Decision requested**: in one sentence.
   - **Context**: for the human who comes back to the project after
     weeks, three paragraphs first, each led by its name in bold: **The
     project.** (what it does, and for whom, even if the human knows it),
     **The work.** (the goal of the work in progress, what is done and
     what remains; their past decisions told by their content and date,
     not by their number) and **The question.** (what raises it now).
     Then the details, on the spot, not a pointer: at least sixty words in
     all, and each term proper to the project explained where it first
     appears.
   - **Cited elements**: each identifier described in plain words, with
     the fingerprint of the version read (`- B-NNNN@xxxxxxxx — what it is,
     in one sentence`); never an identifier alone. A protected file to
     have approved, those of an update, is written there on its own line,
     its path and its new fingerprint, nothing else: these lines need no
     description, and `python3 .socle/socle new request "<decision>"
     --protected` writes them.
   - **Where to look**: a link to each document to read
     (`python3 .socle/socle url <path>`), and what to check there.
   - **Options**: for each, the effort, the risk, the reversibility.
   - **Consequences**: if the human approves, if they reject, without an
     answer.
   - **Recommendation**: what is verified kept apart from what is assumed.
   - **Possible answers**: a list `` - `value` — meaning `` that offers
     the base answers, the same in every request: `approve` (the
     recommendation), `reject` and `insufficient-context`; a choice request
     adds its options, and no synonym (`accept`, `yes`…). Only `approve`
     authorises changing a test or a threshold key the request names.
3. A request beyond half its budget (`new request` gives it) is read
   cold before being pushed; a shorter request, or one that only approves
   protected files by their fingerprints, leaves without it. The reader:
   a subagent (the `Agent` tool), whose only message is the brief of `python3 .socle/socle review
   --request D-NNNN`, as is. It receives explicitly at launch (`model`)
   the most capable model available up to Opus, whatever the session's,
   on the latest version of its family (an alias that designates an older
   one: without `model`, it inherits the session's); Fable, if available,
   only if the human asks for it. It reads the
   request as the human who has not opened the project for three weeks,
   and returns in a single message, launching no tool, what it understood
   and what it lacks to decide. A report that counts a tool
   launched means a reading that was not cold: the recap says so. Rewrite what the human would not understand either;
   set aside, with a reason, what does not help to decide or what a linked
   document already gives. The recap says so: `Cold reading (<model>): <n>
   points, <k> fixed; set aside: …`. An agent without subagents skips this step,
   and its recap says so.
4. Commit and push the request as is, then give its link
   (`python3 .socle/socle url D-NNNN`) in the conversation. Work on
   something else while waiting for the answer (policy, point 8).

## Waiting for the answer

A request posed, or a question in the conversation: the turn that ends
on waiting for the answer, which has no set time, first prepares the
handoff (the `socle-handoff` skill), with no start time. The human
answers here, or in a new session, where they write "resume", then
their answer; the recap tells them both. If they answer here, the
session removes the handoff in its first commit, and carries on.

## Relaying an answer

1. Write the human's exact text into a file.
2. Record the answer:

```sh
python3 .socle/socle answer D-NNNN <answer> --relayed --by <name> --quote-file <file>
```

3. Copy the answer into the journal, with its exact text.

The answer is recorded as soon as it is given, committed and pushed at
once. It covers the change it
authorizes (an expected value, a guardrail key, a protected file) in its
pull request, or later, merged, as long as an open task cites it and
what it names has not moved since the request: the task that makes the
change cites it, and is closed with it.

An answer is only relayed to a request pushed as is. An answered request
is frozen. The answer `insufficient-context` sends the request back:
rewrite it as a new request that replaces it and cites it in its cited
elements.

A test the request names, changed before the answer, stays in the tree; if
the socle's CI is required, it is committed and pushed after the request.

## A protected file the human committed themselves

It is on a branch of their own (GitHub's web editor opens one). After
`git fetch origin`, on the agent's branch, never in a detached copy, in
this order:

1. the request, written by `python3 .socle/socle new request
   "<decision>" --protected --from origin/<their branch>`, committed and
   pushed;
2. the answer, recorded, committed and pushed;
3. `git merge --no-edit origin/<their branch>`.

## A design to settle

A need whose design is not settled first asks its question of intent, in
the conversation, in a few lines: the need as the agent understands it,
the choice that remains, its recommendation; the answer is recorded in
session (below). It asks only for the intent, what the human wants to
obtain, and says what happens today, in words understood without the
code or the agent's reasoning. A reversible and measurable choice of
approach is not asked there: it falls to the agent, which writes it as
an ADR. Then its specification and its code are done in the same batch,
the specification first. What remains costly to undo then
goes into a request, a short one; the rest, the agent decides and writes
as a decision.

## Filing the human's word by its nature

A word of the human that holds beyond the turn is written before going
on, its exact text kept, and in the journal, by its nature:

- a working rule for the agent (a preference, a prohibition, a way of
  doing): a directive (`socle new directive`), which every start injects;
- a decision about the project (a choice, a priority, an authorization):
  a decision, recorded in session as below;
- a word limited to the session: a dated line of the active work, which
  leaves with it;
- an expectation ("not before X is done"): a need with the status
  `blocked`, which says what it waits for; it is lifted by closing it.

## Recording a decision taken in session

What the human settles in the
conversation, of their own accord or on a short question asked in the text
of the answer, is recorded at once, with their answer word for word;
`--about <path>` designates what it approves:

```sh
python3 .socle/socle decision "<question>" <answer> --relayed --by <name> --quote-file <file>
```

A decision the human gives of their own accord, without being asked (a
choice, an authorization, "delete this test"), is recorded with no invented
question and no answer to choose: their exact text, under a title that
states it in one sentence and names nothing they do not name. It is
approved, and authorizes what it names as an approved request does:

```sh
python3 .socle/socle decision "<the decision in one sentence>" --unprompted --relayed --by <name> --quote-file <file>
```

A directive of the human is only lifted by their word: it is recorded
this way, in session, then the directive becomes `lifted`, with
`lifted-by : D-NNNN`, that decision.

Content shown in the conversation that the human approves (a format, an
example, a text) is first written as is in the repository, then the
decision designates it (`--about <path>`), and the tasks that follow from
it cite that path.

**The light variant**, for expected values changed mechanically, tests
that read a format the human has just approved: a question in the
conversation that names each test, with its value before and after; its
answer is recorded word for word as a decision taken in session, whose
text (`--question-file`) names the tests, and is committed with them. Any
other change of an expected value, or deletion of a test, keeps the
written request.

## What the agent never does

Answer on the human's behalf (`socle answer` without `--relayed` and a
quote), or run `socle approve`, which is for the human only.
