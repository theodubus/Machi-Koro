---
name: socle-update
description: Update the project's socle from its public repository, from the installer to the pull request. Use when the human asks to update the socle ("update the socle"), or when a message has this skill read in a clone of the socle.
---

# Updating the socle

The installer says what the update changes: on its "update: engine …"
line, the last release note of the previous copy and that of the new
one; then the notes the project's copy did not have, in full those that
ask for an action, by their title the others, whose text stays in the
file it names. This skill gives the procedure, the same for every
project; it repeats no note. What the human adds to the request holds
for this update only: nothing of it is written into the project's
directives.

## The steps

1. Start from a clean tree. The open pull request that this session
   opened, or that its handoff made its own, carries the update (one
   open at a time). Another session's, on whose branch a cloud agent
   cannot push: ask the human at once, to merge it first, or to open a
   pull request for the update alone, on a new branch from the default
   branch. Without an open pull request, a new work branch from the
   default branch. A shallow clone
   (`git rev-parse --is-shallow-repository` answers `true`) is completed
   first: `git fetch --unshallow`.
2. Clone the socle's public repository outside the project, without
   adding it to the session: `git clone --depth 1
   https://github.com/theodubus/socle /tmp/socle`. A `/tmp/socle` from
   an earlier session is deleted first; the one this session cloned to
   read this skill serves as is.
3. At the project's root, run the installer, its target written out in
   full: `PYTHONPATH=/tmp/socle python3 -m socle install --target .`,
   without giving `--owner` or the adapter again: the project's are in
   place, and kept. Only a project with several adapters, one per
   language, names them all with `--adapter`, the main one first, as at
   installation. Then, in a cloud session, name the session outside any
   batch, another one possibly running the batch in progress:
   `python3 .socle/socle session-title running "update of the socle"
   --batch none`, set by `set_session_title`.
4. Read the notes printed in full, and do what each asks. Then check
   what an update keeps: nothing changed in the project's policy,
   adapter or guardrails, beyond what a note asks; `python3 .socle/socle
   state` without a new "!! cut" line: one it already printed before the
   update is not a fault. The text of the other notes is read with the
   reading tool or `sed`, never with an inline script, which the hook
   refuses. Whatever else the installer says, an
   exceeded budget for instance, is handled as it says.
5. Follow the installer's "What now" steps, in their order, and the
   project's case: in a cloud session, the request that cites each
   changed protected file (`python3 .socle/socle new request
   "<decision>" --protected`), written with the editing tool, at the path
   the command prints, and the key of each guardrail that has to be
   loosened, pushed alone, then those files committed and pushed, so that
   the human reads them in the pull request before answering. What a note
   made you do is committed with those files, never with the request: the
   old engine, still in place, would refuse it in CI.
6. Open the pull request if there is none, and give the human the
   request's link.
7. Once the answer is recorded and pushed: `python3 .socle/socle ci`
   passes; before it, it fails on `protege.fichiers`, by construction.
   The merge follows the project's rule (skill `socle-batch`).
8. End, in the message that closes the update, with the link of the socle
   defects noted along the way (below), under "For you". Nothing to note:
   neither link nor report.

## A socle defect

What the socle did wrong during the update, an unfounded refusal of the
hook or a wrong step of this skill included, is noted as soon as it is
seen, the new engine in place: `python3 .socle/socle new defect "<what is
wrong>"` sets its entry, which the editing tool fills in at the printed
path. It is committed with the protected files, never with the request.
Its text will become public: a small example in place of the project's
code. `python3 .socle/socle defects` then returns the link, a single one
for all, and says what to do with the human's answer.
