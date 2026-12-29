---
name: socle-handoff
description: Hand over to a new session, at the end of a batch, near a usage limit or before a long wait — write the handoff in the memory, then schedule the next session or tell the human to ask for the resumption, depending on the mode, with the guard against duplicated work. Use it after the tidying up of socle-batch, when the human changes the mode, and when the guard of a resumption refuses the handoff; accepted, the resumption follows its steps without this skill.
---

# Handing over to a new session

A session chains the batches its budget allows (the `socle-batch`
skill). When it stops, it writes its handoff, commits and pushes it; the
next session finds it and judges its guard. The handoff's times are in
UTC; those the human reads, in their own time.

## The two modes

- **Scheduled session**, by default: the agent creates the next session
  and schedules its wake-up.
- **Prompt to copy**: the recap tells the human to open a new session
  and ask there for the resumption.

The mode is the one a directive in force states; without one, the
scheduled session. The human changes it by saying so: the agent records
their words in session, lifts the previous directive and writes the new
one (`socle new directive`), with its exact text (skill `socle-request`).
Switching to the prompt to copy cancels what is scheduled, the
task deleted (`delete_trigger`) and the created session archived
(`archive_session`), and says so, with the link of each cancelled
session.

**For this once.** "Manual" or "auto", said without speaking of the
default ("from now on", "by default"), asks for the other mode this once:
the mode does not change, no directive is lifted or written, and nothing is
committed for it. "Manual" cancels what is scheduled, as above, or
schedules nothing; the handoff already written is resumed as is. "Auto"
schedules the next session, and a session that its scheduled task woke does
the same, within the bounds, until the human's next message.

The prompt to copy also applies, the recap saying why, outside a Claude
Code cloud session (without `create_session` or `create_trigger`), and
at a bound.

## The moment

| The moment | The time of the next session |
| --- | --- |
| Batch delivered | right away: the next minute |
| Tidying up ten points from a limit (`socle-batch`) | the reset of that window, plus five minutes |
| Before a wait of more than an hour (a long CI, a given time) | the end of the wait |
| Before waiting for the human's answer | none: without `--scheduled` |

A shorter wait runs in the background, control handed back.

A session starts only if its batch's estimated cost fits in what
remains of the five-hour window, the tidying-up margin included, and
never on a week beyond 75% (the default of `[handoff] week_ceiling`,
which the policy sets; at 100, the week sets no bound): otherwise, its
time moves back to the reset of that window, plus five minutes. The
command computes this time, or takes the one the human asks for
(`--start`): with `--scheduled`, `--usage <five hours>@<reset>,<week>@<reset>`, read as for
the wake-ups (`--help`). The cost is the largest
of the last three measured closed batches; without a measure, `--cost
<five hours>,<week>` gives it.

## The bounds

Nothing is scheduled, and the recap says to ask for the resumption:

- when the next batch has no ready task in the state, nor the backlog
  outside the human's, unless it awaits only its review and delivery, or the direction review is due; a
  request that does not block it does not stop it;
- after two batches run without a message from the human, the current
  batch included;
- when the platform refuses to create the session, or would create it at
  the end of its lineage (`lineage` of `get_session`: `depth` + 1 =
  `limit`), where neither a wake-up nor a handoff can be armed.

The chain (`--chain`) counts these batches: 0 if the human wrote in the
session; otherwise, that of its handoff, plus one. Their message
relayed, or written in the previous session since the handoff, counts. The prompt to copy
carries 0. With `--scheduled`, the command refuses it at the first two
bounds.

## Writing the handoff

First the tidying up (the `socle-batch` skill, "Changing sessions"): the
journal entry that states the handoff, without the links only the recap
will give; the wake-ups and the local draft branches removed; no
computation left in the container, which is archived; every wait stated
in `--waiting`. Then, with `--scheduled` for a scheduled session:

```sh
python3 .socle/socle handoff write --chain <n> --waiting "<what is waiting>"
```

The handoff is committed last and pushed, before any merge of the pull
request: when the agent merges it itself, the handoff is its last commit,
`--waiting` stating the merge to come. The merge carries it to the
default branch, and the branch, which the host deletes, is not pushed
again. Then the guard, without arguments, must find it waiting (its
steps are for the new session); otherwise, nothing is
scheduled, and the recap says why:

```sh
python3 .socle/socle handoff check
```

Nothing is pushed afterwards; a commit needed later, before the merge,
rewrites the handoff (`write`, without `--usage` before its departure)
in that same commit, and the guard runs again.

## Scheduling

The handoff written with `--scheduled` (above, `socle-batch` tidied up):

1. `create_session`, without `prompt`: `source_url` the repository's
   address; `source_revision` the default branch, always: the guard
   places the session on the handoff; `outcome_branch` the work branch;
   `model` this session's; `effort` its own, which is not inherited
   (refused, the call is made again without it); `title` and `append_system_prompt`, the
   `title` and the `instruction` the guard prints; `tags` `["passation"]`.
2. `create_trigger`: `name` "Handoff — <repository>";
   `persistent_session_id` the created session; `run_once_at` the
   `departure` the guard prints; `prompt` "resume — scheduled session"; `initiation`
   `own_followup`.
3. `Next:`, never `For you:`, gives the link of the created session, its
   time and how to stop it.

If a call fails, the created session is archived, and the prompt to copy
replaces the scheduled handoff, the recap saying why.

## The prompt to copy

The recap says it, with the reason for changing sessions: "In a new
session, write "resume"".

## The new session

On a first message that asks to resume or continue the work, whatever
its form ("resume", "continue", "pick the work back up"), or on the
scheduled task's, the agent runs `git fetch --prune origin`, then the
guard without arguments. Refused, the session does nothing else but say
so, with its reason, in its last message. Accepted, it follows the steps
the guard prints, without loading this skill: it places itself on the
reference the guard names, first reads what changes if its local head
was behind, and its first commit removes the handoff, pushed at once,
then `python3 .socle/socle prune-branches` deletes the previous
session's branch, which its own now contains, if it had another one;
its chain is the handoff's plus one, woken by the scheduled task, 0 if
the human asked. Without a handoff, it does what a new session does,
and says so in its first message.

## The open pull request

A session whose guard accepts the handoff, scheduled or asked for by the
human, continues the open pull request of its branch without asking: it
becomes its own. It merges it if the policy allows the agent to, under
the conditions of `socle-batch`; otherwise the human merges it.

Carried by another session's branch, where the new session does not push
(a cloud session pushes only to its own), the pull request becomes its
own all the same, without its pushing there. The guard's steps say how: if
the policy allows the agent to merge, the session opens its own pull
request, which carries the other's commits, and merges it; GitHub then counts
the other as merged. Otherwise, the human merges the other first.

## Seeing and stopping

The last message of the created session says what it did, why the chain stops or what the guard
refused, and what is up to the human.

The human stops it by writing "stop" in the session that scheduled it,
while it runs; afterwards, by saying "manual" in a session of
the project, or by deleting its task from the list of scheduled tasks of
their account and archiving the session. A session they open while a
handoff is waiting tells them at the first turn (the `socle-resume`
skill), and cancels it only at their request.

## The old session woken up

A failed turn or a restarted container in the created session may give a
turn back to the one that scheduled it. It says so in one line and does
nothing else.

The wake-ups of `socle-resume` remain, in both modes, as long as work
remains to resume.
