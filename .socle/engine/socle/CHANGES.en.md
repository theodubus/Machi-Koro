# Socle release notes

What each change to the socle changes for an installed project, and what the
project's agent must do about it. One entry per change, the most recent
first, under an identifier that never changes: the date of the change and a
letter. On an update, the installer gives the entries that the project's
engine copy did not have, and the commit message it proposes names their
identifiers.

The entries are filed under the version that published them. Its number
says whether to update: the last digit goes up for fixes that ask nothing,
and can wait; the second one, when the update is worth it or asks for
something. Those under “Unreleased” are not published yet.

Each entry says, in a paragraph that starts with “To do:”, what the
project's agent must do. When it has nothing to do, that paragraph is
written “To do: nothing.”, or “To do: nothing;” followed by a detail that
asks nothing: of such an entry, the installer prints only the title,
under a line that names this file. Any other form (“nothing, unless …”,
“nothing in the project …”, an action) is printed in full, before them.

# 0.7.0 — 2026-12-28

## 2026-12-28-g — The documentation in four texts, one per question; the guide keeps only the human's actions

The guide had grown to nine times its size, one rule at a time, and mixed what the human does with what the agent must know. Each thing now
has a single place, in French and in English, except the home page, in French:

- the home page of the socle's repository: what it is, what one gains from it, everything it does, how to install it;
- the guide (`HELP.en.md`, which `socle help` shows): what the human does and says to the agent, filed by what they want to obtain;
- how it works (`HOW-IT-WORKS.en.md`, new): how it works, and what each protection stops and lets through;
- the reference (`REFERENCE.en.md`, new): the detail of each rule, each setting and each rare case. What the guide said of the installation,
  the directives, the requests, the protected files, the batches, the merge, the sessions, the hook, the CI, the update, the adapter and the
  public copy is there, under the heading of the same name.

An older note that points to the guide for a heading it no longer has therefore points to the reference. `socle help` ends by saying where the
two other texts are. The instructions also say that the agent, when a decision is up to the human, carries out what does not depend on it
before stopping; and the `socle-request` skill, that a test changed while waiting for its answer is committed and pushed when the socle's CI is
required.

To do: if a document of the project points to a heading of the guide, check that it is still there, otherwise point to the reference.

## 2026-12-28-f — The hook allows the agent's merge even when the CI skips jobs, and says what holds it back

In a repository whose CI keeps some jobs for pull requests or for the default branch, every commit carries skipped ones, and the hook, which
wanted “success” everywhere, never allowed the merge that note 2026-12-26-e promised. A skipped job no longer holds it back, if at least one
other succeeded; a failure, a cancellation, a neutral or running check still do. It also accepts `-f merge_method=…` before `-f sha=…`, and
tells the agent which check held it back, instead of staying silent without a word.

To do: nothing.

## 2026-12-28-e — The resumption finds the project's finished sessions behind those of the other projects

In a cloud session, the resumption looked only at the last ten sessions of the account, all projects mixed, to archive the project's finished
ones: a finished session that ten others had followed never left the list again. It now reads on, up to a session of the project already
archived and created more than two days ago, four more pages at most. A session opened without a handoff does the same.

To do: nothing.

## 2026-12-28-d — The direction review also counts the batches that were open when the previous one was held

The direction review file gave the highest batch for the `direction-review` field, even one still open, and the state counted only the batches
with a higher number: a batch open during a review and closed after it never counted, and the next review came too late. The file now gives
the last closed batch, followed by the batches with a lower number still open, and all of them count once closed. A field already written
reads as before.

To do: nothing.

## 2026-12-28-c — A session opened for something else, while a handoff is waiting, no longer leaves the previous session open without saying so

A cloud session opened for a socle update started from the branch of the previous session, rewrote its handoff, and left it in the list. At
the end of a turn, `socle session-title` now tells the agent, once, what becomes of the session that wrote the handoff: to archive if it
carries its work; otherwise to leave to the one that takes it over, and to tell the human, with its link.

To do: nothing.

## 2026-12-28-b — A socle defect already received is no longer asked of the human again

A project asked the human twice to send a socle defect that had already been received: the agent copied a line written before it was sent. The
end of the turn now refuses, once, a "For you:" that names such a defect; it names its issue and gives the command that closes it. When a
handoff is taken over, the guard also has the state run again, since the one of the start may have been computed before it.

To do: nothing.

## 2026-12-28-a — A socle update that is worth it is told in every recap, until the human starts it or dismisses it

The state had it told once per session, under "Next:": a project told it in a waiting message, and the human did not see it. It now has its
own line, right before "For you:", in every recap. If the human dismisses it, the agent records their words in the journal with the
`version-dismissed` field; the state then says nothing about it until the next version.

To do: nothing.

# 0.6.0 — 2026-12-26

## 2026-12-26-e — In auto mode, the hook itself allows the agent to merge its pull request, once the CI is read green

Under a policy that allows the agent to merge, the judge of Claude Code's auto mode still refused it at times in a cloud session, with no
human to answer, and the work stopped there. The hook now allows it in its place, for the guide's command only, alone in its call, on a
head this clone has pushed, when GitHub says all the checks of that commit finished and succeeded. At the slightest doubt, it stays silent,
and Claude Code judges as before. Under a policy that keeps the merge for the human, nothing changes.

To do: if the policy allows the agent to merge, tell the human: Claude Code no longer checks this merge itself; to take it back, they give
the merge back to the human in the policy (the guide, “Merging by the agent”).

## 2026-12-26-d — The agent merges its pull request even when it has already committed the next work

Under a policy that allows it to merge, the agent goes on working while it waits for the CI; once it was green, its local head often had
one more commit, and the hook refused the merge. It now accepts it for any branch head this clone has pushed. A head it did not push,
another repository or another form of the command stay refused.

To do: nothing.

## 2026-12-26-c — The instructions say in advance that a commit runs in its own command

The pre-commit hook refuses a second commit in the same command, `git revert` included: the agent's filter runs only once per command.
Nothing said so before the refusal, which one project met thirteen times in twenty-one batches. The socle's section says it.

To do: nothing.

## 2026-12-26-b — A word of the human that holds only for the session no longer becomes a directive

The instructions filed as a directive any word that holds beyond the turn: "for this session" stayed in force there, to be lifted by
hand, and applied to the following sessions if the agent forgot it. It is now written, dated, in the active work, which every
compaction gives back, and in the journal; it leaves the active work with the session.

To do: if a directive in force held only for one session, offer the human to lift it.

## 2026-12-26-a — A socle defect already sent is no longer asked of the human again, even if they do not say so

The agent gave the link to an issue again until the human said they had sent it. The socle's repository now marks each defect it
receives, and the project reads these marks through git, at startup and when the agent runs `socle defects`: a received defect leaves
what is up to the human, and the state gives the agent the command that closes it. Nothing is read without an open defect, nor for a
project whose name is a private term. A defect too long for a single link still waits for the human's word.

To do: nothing; the defects sent before the update are marked too.

## 2026-12-25-b — The end of turn no longer calls stale a handoff that is already merged

A cloud session opened after the merge keeps a local reference to the branch GitHub deleted, set on the default branch. The end of
turn then took the merge for a commit pushed after the handoff, and advised rewriting it; `socle session-title running` said that no
handoff was waiting. A commit really pushed after it is still reported.

To do: nothing.

## 2026-12-25-a — The index of decisions can be read whole however many there are, by pages

Claude Code shows only the first 2 KB of an output over 30,000 characters. Beyond some 200 decisions, `socle show --index decisions`
and `socle new adr` got there: the agent decided without having read the index, under a fingerprint that said otherwise. An index that
is too long now cuts its titles, then prints by pages; the end of each gives the command for the next. A shorter index does not change,
and the fingerprints already cited stay valid.

To do: nothing.

## 2026-12-24-p — A branch the agent keeps no longer comes back to the human at every start

A remote branch with no activity for seven days was given to the human, to deliver or delete, even when the backlog said why it is
kept. The open entry that says so now names it, `branch : proto/trial` on its metadata line: the state lists it apart,
`socle prune-branches` leaves it, and closing the entry returns it to the ordinary sorting.

To do: if the state gives the human a branch the backlog says is kept, name it in that entry.

## 2026-12-24-o — A marker erased from the socle's section is said before the commit, and the update no longer sets the section twice

An agent rewriting the project's part of `AGENTS.md` could erase the line that opens the socle's section: nothing said so, and the
next update added a second section below the old one. `instructions.source-unique` now requires this section exactly once, between
its two markers. The installer regenerates it in place when only the first one is missing; in any other case, it leaves the file as
it is and says what to put back.

To do: nothing; a project whose section is already doubled or without a marker is told so, with the repair.

## 2026-12-24-n — Under Kotlin, `test` and `testClasses` defined in the Gradle root silence the warning about skipped tests

With a multiplatform or Android module, the installer said again at each update that the adapter's JVM commands skipped its tests,
even when the root build defines these tasks for every module. It now reads the tasks of the root, and its message gives this way
out next to the other one, changing the copy of the adapter.

To do: nothing.

## 2026-12-24-m — The installer says the compaction window it sets in Claude Code's settings

It added to this protected file, which the human approves, the whole window of each model, without a line to say so; it only
showed in the diff. It now says each window set and its models, and nothing when it sets none.

To do: nothing.

## 2026-12-24-l — Filing a lifted directive no longer changes its fingerprint

`socle archive` lowers by one level the headings of the directive it files in the journal, and its fingerprint changed with them:
the decision that lifts it, if it cites it as it is asked to, was refused by `memoire.lectures`, and an answer already given froze
it. A filed entry now keeps the fingerprint it had; the one it carried since it was filed is still accepted.

To do: nothing.

## 2026-12-24-k — A test that asserts after a multi-line string is no longer said to have no assertion

In Kotlin, Java, C# and Rust, `tests.creux` counted braces line by line: a JSON text between triple quotes, its opening brace on
the line of the quotes, closed the test function before its assertion, and a right test was refused. These strings are now read
whole. A test that asserts nothing is still refused.

To do: nothing.

# 0.5.0 — 2026-12-24

## 2026-12-24-j — A socle defect is noted in the project, and leaves through a link that the human sends

A socle defect seen in a project used to be copied by hand, from a list or from the report of each update. It is now noted in the
backlog as soon as it is seen, with `python3 .socle/socle new defect "…"`, and `python3 .socle/socle defects` returns the link to a
public issue already filled in, which the human reads over and sends: a single link for all, at the end of the batch or of the
update, right away if one of them blocks. The state gives it again in every session until the human says it is sent. A defect that
carries a term of the private list goes into no link. The `socle-update` skill no longer asks for a report.

To do: if the project already keeps its own list of socle defects (a file, a section, backlog entries), once the new engine is in
place, note with `socle new defect` each one that has not been passed on yet, its text carried over and its
line “Seen with socle …” corrected to the version where it was seen; when in doubt, note it, a duplicate is recognised on arrival. Then remove the list, with whatever asks to keep it in the project's instructions and skills,
and give the human the link at the end of the update. If a directive of the human's asks for that list, offer to lift it. Without
a list, nothing.

# 0.4.0 — 2026-12-24

## 2026-12-24-i — A project can choose the Ubuntu version of its CI

The socle's workflows run on the latest Ubuntu that GitHub offers, which moved to 26.04 in late 2026: a project whose tools
depend on that version could not choose it, since the installer rewrites these files. The adapter's `ci_runner` key, for instance
`ci_runner = "ubuntu-24.04"`, sets it for the CI, the mutation sweep and the public copy; the adapters' specification describes
it. Without it, nothing changes.

To do: nothing; the adapter is a protected file, which only the human has changed.

## 2026-12-24-h — An apostrophe in a comment no longer makes a tested function look untested

In a test file, the apostrophe of a comment opened a string that the one of the next docstring closed, and the code up to the
docstring after it disappeared: `tests.code-teste` refused a function that was tested. A quote or the opening of a block in a
comment did the same in JavaScript and Rust. End-of-line comments are now skipped whole.

To do: nothing.

## 2026-12-24-g — The socle's CI no longer runs twice on every push to a branch that has its pull request

Its workflow started for the push and for the pull request, on the same commit: a private project paid its minutes double, and
one used up a whole month of them. On a push, it now starts only on the default branch, by its name, and for a tag; every pull
request is still judged on each push to its branch. A branch without a pull request is no longer judged by the CI before it
opens one, only by the hooks. The installer asks the origin for that name and says it; when nothing gives it for sure, every push is
still judged. With a public copy, nothing changes. The `socle-batch` skill also says that GitHub starts nothing for a pull request in
conflict with its base.

To do: nothing; a default branch that changes name asks for running the installer again.

## 2026-12-24-f — The installer says the protected files of an update in one line, and its steps can be read

Its audit printed a long line per protected file, about sixty at each update, more than half of its output: the "What now"
steps, below, got lost there. `socle check --short`, which it runs, now says them in one line, with their number and the
command that lists them. The `socle-update` skill also says to write the request with the editing tool, at the path its
command prints: the hook refuses a path that the shell computes.

To do: nothing.

## 2026-12-24-e — An action the human cannot take yet is no longer given to them as something to do

A `for: human` entry that still waited for another entry, through its `after`, was already listed among what is up to the
human: the agent gave it back to them at each recap. The state and the roadmap now tell it apart, with what it waits for, and
it comes back on its own once that wait is over. The same goes when a request without an answer, or its need, holds it back.

To do: nothing.

## 2026-12-24-d — On an update, what a note makes the agent do is committed with the protected files

Pushed with the approval request, so before the new engine, something a note asked for was refused by the CI, where the old
engine was still judging. The `socle-update` skill says to commit it with the protected files.

To do: nothing.

## 2026-12-24-c — In a long turn, the pre-commit hook tells the agent that its conversation has become expensive

The size of the context was only given at the end of the turn, and a batch done without the human holds in a single turn: a
session went from 85,000 to 700,000 tokens with nothing to warn it, each call rereading the whole. Beyond the same threshold,
each commit by the agent now shows it in one line, with what to do: hand what follows to a subagent, or finish the current task
and hand over. Nothing is refused. The `socle-batch` skill also says to hand to a subagent a task that looks at many images,
since each of them stays in the context.

To do: nothing.

## 2026-12-24-b — An update of the socle merged while a handoff is waiting no longer blocks the resumption

The handoff guard refused as soon as the default branch had received memory since: an update of the socle between two sessions
of a batch was enough, and the human had to decide. It now looks at whether the batch of the handoff and its tasks have moved
there. If they have not, the resumption starts, and one more step makes it merge the default branch into its own, once the
handoff is removed. A session that worked on the batch, or a branch not merged yet, still makes it refuse.

To do: nothing.

## 2026-12-24-a — A private CI that GitHub does not start is no longer blamed on used-up minutes alone

With a public copy, `socle public-copy result` said the free minutes of the month were used up as soon as GitHub refused to
start the CI of the private repository, and gave the day they come back. GitHub gives the same refusal when a payment did
not go through, and nothing then starts again on the first of the month. The command names both causes, and sends the human
to the billing page of their account, the only one that tells them apart. The guide also says that the copy leaves from the
private CI: once that has stopped, it no longer leaves.

To do: nothing.

# 0.3.3 — 2026-12-24

## 2026-12-23-p — A renamed default branch no longer misleads the engine under a recent git

Since its version 2.48, `git fetch` notes the default branch of the remote repository by itself, but does not correct that
note when the branch changes its name. The engine believed it, and its checks failed on a branch that was gone. It now takes
a branch that exists.

To do: nothing.

## 2026-12-23-o — The session that handed over no longer stays in the list, and the guard no longer takes its commits for another's

Two defects of the handoff, seen by a human. The session that had written the handoff stayed in their list when the
platform wrongly credited it with unpushed work, or when it still waited for a CI or a reminder: the next one now takes
over that wait and archives it, with all the earlier ones that handed over. Only a turn or a computation still running there
keeps them, until it finishes, a recurring task the human gave them, or work they asked of them since.

And a request to resume could be refused as if another session had worked: it was enough that the previous session had
committed between writing its handoff and committing it, once its branch was merged and deleted.

To do: nothing.

## 2026-12-23-n — The CI of a private project can run in a public copy of its code

GitHub counts the CI minutes of a private repository, not those of a public one. A project can now
stay private, memory and history included, and push its code alone to a public repository, where
its tests and the socle's self-test run; the private repository only runs the checks, one to two
minutes per push. The human says what may leave, in the policy, and nothing leaves without their
approval; everything else stays, and what leaves is read again before it does. The agent reads the
verdict of both halves with `socle public-copy result --wait`. The guide says when to choose this
way and its steps, “A public copy for the CI of a private project”.

The CI of a project whose default branch is named neither `main` nor `master` now recognises it too:
it judges the first push of a branch from there, instead of without a base.

To do: nothing; a project that declares no copy keeps its CI as it is.

## 2026-12-23-m — A fix is judged before it leaves, and an approved request always admits it

A fix delivers a test that fails on the commit before, which only the CI checked. Refused there, it
was already pushed, with no way out: one more commit changes nothing, redoing it takes a forced
push, and an approved request admitted it in two cases only. JustCook had to publish its branch
again, with the human's agreement, to get out of it.

The hook before the push now replays the tests of the fixes about to leave, three minutes at most,
and refuses the one the CI would refuse, while the commit can still be redone. Each commit is
judged only once: pushed again as it is, it leaves, and the CI decides. Once pushed, a request that
the human approves and that names the commit admits it, whatever the fault. The refusal says which
of the two ways out applies. A pull request already blocked by `tests.regression` is freed that way.

To do: nothing.

## 2026-12-23-l — A cloud session that opens is named with the agent's first action

The name of a session (status, time, repository, subject) was only set if the agent loaded the
`socle-resume` skill: some sessions worked for a long time without it, or until the end. The
start-up state now asks for it at the top, with the command and the identifier of the session.

To do: nothing.

## 2026-12-23-k — The private memory, in a second repository or encrypted, is removed from the socle

The two private memory modes (`[private] mode` of the policy) are gone: their commands, their
checks, their page in the guide and the `socle-private-memory` skill go with them. No known
project used them, and the second repository did not work in a cloud session. A project that keeps
one loses nothing: the installer refuses to update it, and the `prive.mode-retire` check says what
to do with it.

The list of private terms stays, for a private repository whose code may become public. It lives
in `.socle/private-terms.txt`, and `prive.fuites` refuses a changed file that contains one of its
terms, outside the memory and the agent's instructions. Commit messages and pull requests are no
longer judged: those of a private repository stay private. The review before publication (`socle
reviewed`) goes too.

To do: nothing; the update removes the skill itself, a protected file its request already cites.

## 2026-12-23-j — The agent can arm GitHub's auto-merge, where it is allowed to merge

Under a policy that allows the agent to merge, the hook lets through, in a cloud session, the
request for the auto-merge of its pull request, and its cancellation: GitHub then merges by
itself once the checks it requires are green. The hook reads the head of the pull request from
GitHub, and refuses if it is not the last commit the agent pushed. The direct merge stays, and
nothing changes under another policy.

To do: nothing.

# 0.3.2 — 2026-12-23

## 2026-12-23-c — A new session finds the project's private memory again, or says how

In companion mode, a new container only had the public repository: the state said
the private memory was unavailable, with neither address nor command, and that
nothing was up to the human. The start of a session now clones the private
repository at the commit of the lock, at the address the human gave; otherwise the
state says the command, and what is up to the human. `socle private recover` does
the same on request. Resuming a handoff moves the private memory to the lock of its
branch, with `socle private extract`, which fetches a commit the clone does not have
yet.

The address comes from `[private] repo` of the policy, which makes this name public,
otherwise from the variable `SOCLE_PRIVE_DEPOT` of the sessions' environment.

To do: nothing; without an address, the state itself asks the human for it, in a
clone that lacks the private repository.

## 2026-12-23-b — A public push waits until the private commit of its lock is on the remote private repository

In companion mode, nothing required pushing the private repository: the public push
went through, the CI failed, and a recycled container took the memory away. The
pre-push hook now refuses, and gives the command that pushes the private commit, on
a branch named like that of the public repository; `socle private lock` gives it
too, and refuses to move the lock back. A branch already pushed with a lost lock gets
out of it: the refusal says how.

To do: nothing; push the private repository before the public one, as the skill
`socle-private-memory` says.

## 2026-12-23-a — The private memory is judged against its own base, and a private approval counts only once

With a private memory, the engine only read it in its present state. A private
approval already merged covered a loosened guardrail again, without asking the
human anything; the pre-push hook refused a protected file that the human had
approved in private; a private citation already committed was refused as soon as
the cited entry changed; and the index of an all-private backlog always had the
same fingerprint. At a commit of the public repository, the private memory is now
that of the commit its lock points to, or what the filter decrypts. A private
approval covers what the same one would cover in public, no more and no less, and
a private answer can no longer be changed.

To do: nothing; with a private memory, an index fingerprint cited on a branch not
merged yet may be refused once, and the refusal says how to read it again.

## 2026-12-22-s — A more recent push cancels the CI runs of the previous one

Pushes close together piled up their runs of the socle's workflow, and the merge
waited for all of them to end. A more recent push now cancels those of the
previous one, on the same branch or the same pull request. A cancelled run is
not a failure: only that of the last commit counts. On the default branch, none
is cancelled.

To do: nothing; the workflow is a protected file, which the request of the
update already cites.

## 2026-12-22-r — A project's CI no longer runs the socle's self-test on every push

The CI ran the socle's self-test again on every push, for the branch and for the
pull request, four minutes each time, although its verdict does not depend on
the project. `socle ci` now runs it only if the engine, its lock or the socle's
workflow changed since the base, and on the default branch; otherwise, it says
so in one line. An update of the socle therefore runs it before its merge. The
job keeps its name, which the branch protection requires.

To do: nothing.

## 2026-12-22-q — Resuming no longer asks to delete branches when the policy turns that off

The steps the guard prints on resuming asked for `socle prune-branches` even
under `prune_branches = false`, in the policy's `[irreversible]` section: the
command then refused. The step is no longer printed under that setting. A
directive written in plain words ("delete no branch") is something the socle
cannot read: this setting is what tells it.

To do: nothing; this setting is the human's, who writes it in the policy if they
do not want the agent to delete its branches.

## 2026-12-22-p — The state gives the real last journal entry, beyond twenty-six in a day

The state sorted the journal's identifiers as text: from the twenty-seventh
entry of a day, it gave `Z` as the last one, before `AA`. They are now ordered
as they are written.

To do: nothing.

## 2026-12-22-o — A Kotlin test written `= runTest { … }` is read in full

The body of a function written as an expression stopped at its first blank
line: a coroutine test whose assertion came after it passed for hollow, and
`tests.creux` refused it. It is now read up to the brace, or the parenthesis,
that closes what it opens.

To do: nothing.

## 2026-12-22-n — A failure the human has already been told no longer blocks the end of later turns

When the end-of-turn checks failed on something the agent cannot fix, the hook
blocked again on every turn, and the agent repeated its message to the human who
had asked it to wait. Once the failure has been told, later turns of the same
session go through, with the report as a message, as long as neither the files
nor the failing checks change. The commit, the push and the CI still refuse.

To do: nothing.

## 2026-12-22-m — An update the agent cannot push can be undone

The hook kept from any restoring the files that a pending request cites, even
one never pushed: an update whose push was refused could neither move forward
nor be undone. A request the origin has never had no longer keeps them; pushed,
or answered, it does. Claude Code's settings remain the human's: an update that
changed them is not wholly undone without them. And `git restore --staged`,
which only restores the index, is no longer taken for a write: a local commit is
undone that way to correct its request.

To do: nothing.

# 0.3.1 — 2026-12-22

## 2026-12-22-l — The update of the socle ends with its whole report, in a single block

The `socle-update` skill said what the report contains, not when to give it: it
came in pieces, turn after turn, and the human had to ask for it. A last step
asks for it, whole, in a single block to copy. The skill no longer takes for a
fault a "!! cut" line that the state already printed before the update, and says
to read the notes with the reading tool or `sed`, an inline script being refused
by the hook.

To do: nothing.

## 2026-12-22-k — The merge the policy permits the agent is allowed in advance in Claude Code's settings

Under a policy that lets the agent merge its pull request, Claude Code's auto
mode sometimes blocked that merge and asked the human to allow it; a scheduled
session would have waited for them. On installation and update, the installer
adds a narrow permission to the project's Claude Code settings: the guide's
merge command, in the origin's repository. The hook still judges the pull
request and its head. Under a policy that does not permit the merge, nothing is
added, and the permission laid down earlier is removed; the project's own do
not change. Tried on a local session, with a fake `gh`. Claude Code ignores it in
a folder it has not been told to trust: in a cloud session, a request that
comes back is worth reporting.

To do: nothing; Claude Code's settings are a protected file, which the update's
request already cites.

# 0.3.0 — 2026-12-22

## 2026-12-22-j — The socle has numbered versions, and the state says when the next one is worth it

The engine kept the same number at each publication: neither the human nor
the agent knew, without comparing the notes, whether a project was behind,
nor whether it mattered. A version is now published under its number, whose
first two digits say that the update is worth it. At startup, the state of a
project whose origin is online reads the published numbers, through a single
request to the socle's public repository; behind on a version that is worth
it, it asks the agent to tell the human in one line. Behind on fixes only, it
informs the agent alone; up to date, or offline, it says nothing. From this
version on, “update the socle” is enough wherever the project starts from.

To do: nothing.

## 2026-12-22-i — The template placeholder of an entry already pushed can be filled in or removed

`memoire.gabarit` refused an entry left at the template of `socle new` as
long as the default branch did not know it, and `memoire.ajout-seul` forbade
correcting it as soon as its branch was pushed: a project that had one could
no longer push anything. In a journal entry, a decision, a directive or a
fact, what the template had left to fill in can now be replaced or removed
afterwards; any other text stays append-only.

To do: in an entry that `memoire.gabarit` refuses, even already pushed, fill
in this placeholder, or remove it if the real text is next to it.

# 0.2.0 — 2026-11-09

The same number for each publication until the next version: only the
identifier of the last entry tells two copies apart.

## 2026-12-22-h — A new memory entry left at the template of `socle new` is refused

The agent creates an entry, then writes its text. When that writing was
refused, or aimed at another file, the entry left with the template alone,
“<what happened, with its references>” in the journal for instance, and the
CI stayed green: the human's words were lost that way twice. The new check
`memoire.gabarit` refuses it at the end of the turn, at the commit and in the
CI, whatever the type of entry. An entry from before the update is not
judged, and a sentence that quotes the template passes.

To do: nothing.

## 2026-12-22-g — “Manual” or “auto”, asked for once, no longer changes the handoff mode

The `socle-handoff` skill knew only the change of mode: a human who said
“manual” to resume once from another account saw the agent lift their
directive, write a decision and rewrite the handoff. Said without speaking
of the default, the other mode now holds for this once: “manual” cancels the
scheduled session, and the handoff already written is resumed as is; “auto”
chains the sessions until the human's next message, two batches at most.

To do: nothing.

## 2026-12-22-f — A loosened guardrail is pushed under its pending request, the CI refusing it until the answer

A protected file and an expected value that wait for the human's answer are
already committed and pushed under their request; a loosened guardrail was
not: during an update that required raising a budget, the key and the files
that depended on it stayed in the agent's container, and the human answered
without reading them. It now follows the same rule: a request pushed as is
that cites its key (`budgets."AGENTS.md".max_bytes`, for instance) lets it
go, if the default branch requires the socle's CI; the CI stays red until
the answer. Without that CI, it waits in the working tree, and the turn may
end.

To do: nothing.

## 2026-12-22-e — The git hooks judge with the guardrails of what leaves, not those of the working tree

The pre-commit and pre-push hooks judged the index or the last commit, but
with the guardrails present in the working tree: during an update, a
threshold raised and not yet committed got the push of the request alone
refused, although it did not carry it; the other way round, a loosening
committed then undone in the tree passed the hooks, and only the CI refused
it. They now read `.socle/guardrails.toml` and the adapters in the index or
in the commit they judge. The end of turn and `verify` still judge the working tree, with
its guardrails.

To do: nothing.

## 2026-12-22-d — The agent corrects the title and description of its pull request itself

The hook refused any `PATCH` through `gh api`, the only GitHub tool of a
cloud session: the agent opened its pull request, then could no longer
correct its description, which still asked the human for an answer already
given. `gh api -X PATCH repos/<owner>/<repo>/pulls/<n>` now passes, on the
origin's repository and with only the `title` and `body` fields; closing
it, reopening it or changing its base stays refused.

To do: nothing.

## 2026-12-22-c — A cloud session opened without a handoff also archives the finished sessions of the project

The archiving of finished sessions lived only in the steps of taking over
a handoff: a session the human opened otherwise, by pasting a report into
it for example, left the previous one in their list. `socle session-title
running`, which the agent runs on the first turn to name the session, now
tells it, once and on its error output, to archive the sessions of the
project the platform calls `completed`, without unpushed work and that no
scheduled task targets. A session where the human has an answer to give
stays. When a handoff is waiting, or the session has just taken one over,
the command says nothing: the steps of the resumption already say it.

To do: nothing; the next session opened without a handoff gets the rule.

## 2026-12-22-b — A scheduled resumption also archives the previous session when it was waiting for the human's answer

At a scheduled resumption, the step of the chain archives only the
sessions the platform calls `completed`. A session that scheduled the next
one while leaving a question to the human is `blocked`, another sometimes
`review_ready`: they stayed in their list at every resumption. The next
step, which archives the finished sessions of the project, already took
them, but its text read as reserved for a broken chain. It now names them.
A session that is working, that a scheduled task targets or that has
unpushed work stays.

To do: nothing; the next resumption applies the step.

## 2026-12-22-a — `socle prune-branches` leaves the branch of a pull request not merged yet

When a session takes over another's work, its pushed branch contains the
other's: the state asked at once to delete that one, the agent or, if the
origin had refused, the human, while its pull request, still open, would
have closed with it. The command now reads on the origin the head of each
pull request (`refs/pull/<n>/head`): a branch the default branch does not
contain yet, and from which a pull request starts, stays, the command
naming the pull request; the state no longer gives it to anyone. Once its
content is in the default branch, it is deleted as before. A pull request
closed without merging keeps its branch until then too.

To do: nothing.

## 2026-12-21-o — At startup, none of the human's directives is missing while a fact or decision title is shown

When the startup output went over its bound, the directives kept their
share and lost their end, so the most recent ones, next to some twenty
fact titles. The facts, then the decisions, now give them their place
before a single one is cut. The state and the active work keep theirs; the
`!! cut` line still says what is missing.

To do: nothing.

## 2026-12-21-n — A `#[cfg(test)]` on a field or a statement no longer makes the code after it count as tests

In Rust, the `#[cfg(test)]` of a struct field or of a statement made the
whole next block, an `impl` for instance, read as a test module:
`tests.regression` put that code on the parent commit, where it did not
compile, and refused a correct fix. The attribute now covers only the item
it marks: a module, a function or an `impl` as a whole; a field, a statement
or a `use`, alone. Likewise, `tests.creux` no longer takes an `assert!` in
production code for one in a test helper.

To do: nothing.

## 2026-12-21-m — A due direction review is enough to schedule the next session

In scheduled-session mode, `socle handoff write --scheduled` refused when
no task was ready, even when the direction review was due: the agent asked
the human to write “resume” for work it does alone. The command now
accepts it; the bound on batches run without a message from the human
stays. The `socle-handoff` skill says so.

To do: nothing.

## 2026-12-21-l — The whole compaction window also covers the 5.6 generation, and any model to come

The list of models the installer sets stopped at the 5.5 generation: a
session on Claude Opus 5.6 could compact at 380,000 tokens instead of a
million. It now names Opus 5.6 and Sonnet 5.6. So that a new model no
longer waits for a version of the socle, the installer also sets the
general key `autoCompactWindow = 1000000`, which Claude Code caps at the
model's window. A window the project chose, general or for one model, is
kept, and the installer names it; under a general window of the project's
own, it adds no model, which would override it.

To do: `.claude/settings.json`, a protected file, changes at this update:
count it among the protected files the human approves.

## 2026-12-21-k — The `socle-request` skill says how to bring in a protected file the human committed themselves

Nothing told the agent in which order to go about it: merging the human's
branch first runs into the pre-commit hook, and the staged file can no
longer be restored once the request cites it. The skill now gives the
path, on the agent's branch, never in a detached copy: the request written
by `--protected --from origin/<their branch>`, committed and pushed; the
answer recorded, committed and pushed; then `git merge --no-edit
origin/<their branch>`.

To do: nothing; the skill serves the next time the human commits a
protected file themselves.

## 2026-12-21-j — The approval request reads the protected files the human committed themselves on a branch

`socle new request "<decision>" --protected` saw only uncommitted changes:
a protected file the human had committed from GitHub's web editor, on a
branch of their own, had its fingerprint line written by hand. `--from
<ref>`, a branch or a commit, now lists the protected files that merging
that reference would bring, each with its fingerprint there, the one the CI
will expect after the merge; a file it deletes has its word. What the
default branch already has is not listed. An unknown reference, or one that
changes no protected file, is refused, as is a file also changed on the
agent's branch, which would not have that fingerprint once merged.

To do: nothing; the option serves the next time the human commits a
protected file themselves.

## 2026-12-21-i — A scheduled handoff is rewritten without reading the windows again while its departure is still to come

A commit needed after a scheduled handoff has it rewritten in that same
commit, and `socle handoff write --scheduled` required `--usage` each
time, the usage of both windows to read again, even when only “what is
waiting” changed. Without `--usage`, `--cost` or `--start`, the command
now keeps the departure of the same branch's scheduled handoff while it
is still to come, with its usage, its cost and its ceiling: only “what
is waiting”, the chain and the time written change, and the scheduled
task, already at that time, need not move. Departure past, another
branch or a handoff that is not scheduled: `--usage` is still required.
The `socle-handoff` skill says so.

To do: nothing; the next rewrite of a scheduled handoff can leave out
`--usage`.

## 2026-12-21-h — The scheduled session is always created on the default branch

The `socle-handoff` skill created the scheduled session on the work
branch, or on the default branch when the merge had deleted it. A merge
by the agent made after the creation deleted that branch too: the
session would have started on a branch that no longer existed, and the
chain would have broken without anything saying so. The skill now says
`source_revision` the default branch, always, which does not disappear;
the guard places the new session on the handoff's reference in any case,
the work branch while it carries the handoff, the default branch once
the pull request is merged.

To do: nothing; the next scheduled handoff follows the skill.

## 2026-12-21-g — The state warns of a canonical memory or directives file that its next entry would overflow

The `memoire.budgets` refusal fell without warning, at the commit of the
one fact or directive too many. The state now says, with what calls for
action, the canonical memory or the directives file, public as well as
private when it is readable here, that its next entry would push over its
budget: its size, its budget, the next entry estimated at the longest of
its last five, and its way out. For facts: archive in the journal those
that no longer serve, or ask the human for a larger budget. For
directives, whose text is never tightened: move the lifted ones with
`socle archive`, otherwise ask for a larger budget, or to lift those that
no longer hold.

To do: if the state says so at start-up, follow the way out it gives
before the layer's next entry; raising a budget goes through a request.

## 2026-12-21-f — The direction review's computed part says what is still open, and sees the needs that went through the reserve

The dossier wrote “entries opened: N” for everything opened during the
window, even if closed since: at a project's first review, the number read
as today's open backlog. A line now follows it, “of which still open
today”. The reserve was only compared between the two ends of the window:
a need that entered and left in between counted nowhere, and at the first
review, compared with an empty memory, nothing ever left it. The needs
whose backlog file carried the `reserve` field in a commit of the window
now count among those that entered and left.

To do: nothing; the next direction review reads these lines.

## 2026-12-21-e — The direction review's dossier leads to the directives in force, where the human often writes the goal

The goal's sources, in the direction review's dossier, were the
instructions file, the canonical memory, the open milestones and the
archives: never the directives, although the human often dictates the
project's goal there, word for word. The reviewer only received it if one
of the adapter's own inputs cited it. The directives file is now listed,
as soon as a directive is in force.

To do: nothing; the next direction review reads it.

## 2026-12-21-d — A session that the resumption would keep for unpushed work is first judged on its last message

The resumption kept every finished session that had unpushed work:
archiving it would have lost that work with its container. But that work
had sometimes been handed to another session, which had delivered it;
keeping the session then protected nothing, and it stayed in the human's
list. The step that turns sessions to ✅ first reads the last message of
such a session, as data: if it says this work was handed to another
session, and the batch that carried it has closed since, it is archived
like the others. Otherwise the recap says, for each one, what that
message says of the work that remains, so that the human decides without
going to read it.

To do: nothing; the next resumption applies the step.

## 2026-12-21-c — The direction review file carries the project's own inputs, declared by its adapter

The direction review file carried only what is computed for any project,
the backlog's movement: nothing of the measures of its domain, the
strength of a game engine or the accuracy of a model, which say whether
it is getting closer to its goal. The adapter can now declare them, one
`[[direction_review.inputs]]` table per input: `title`, `about`, what it
measures and how to read it against the goal, then `command`, a command
that reads measures already taken, whose output enters the file (4,000
bytes at most, a 60-second timeout by default, set by `timeout`), or
`path`, a file that the reviewer reads itself. The file gives them in a
section "The project's own inputs", after "The written goal"; a
malformed input appears there as such, without being run. With no input
declared, the file is unchanged. The adapters specification details it,
in its section on the direction review's inputs.

To do: nothing; only the human can declare inputs, in the adapter, which
then becomes an adapted copy that updates keep.

## 2026-12-21-b — The resumption also archives the project's finished sessions that its chain does not reach

The resumption archived the finished sessions by walking up its chain,
from creator to creator, and from the session that wrote the handoff.
When this walk broke, on a session not found or one the human opened,
the older sessions stayed in the human's list: the step that turns them
to ✅ did not archive them. It now archives them, those it renames and
those of the project already at ✅, under the same conditions (not
working, no scheduled task targeting them) and without unpushed work;
the recap names those it keeps for unpushed work, which only the human
decides to archive.

To do: nothing; the next resumption applies the step.

## 2026-12-21-a — Before ending a turn on waiting for the human's answer, the session prepares its handoff

A session that ended its turn waiting for the human's answer, to a
request or a question, left no handoff: they could only answer in it,
heavy with its context. The `socle-request` skill says so in a new
section, "Waiting for the answer": the handoff is written before this
wait, without `--scheduled`, since it has no set time, and the recap
tells the human to answer in the same session or in a new one, by
writing "resume" there, then their answer. If they answer in the same
session, it removes the handoff in its first commit and carries on. The
`socle-batch` ("Changing sessions") and `socle-handoff` ("The moment")
skills name the wait; to keep their margin, two sentences that another
text already says leave them: the batch that leaves only once its
blocking findings are fixed (the `socle-review` skill), and the batch
too big for a whole window (the command refuses it, saying so).

To do: nothing; the skills are refreshed by the update.

## 2026-12-20-h — The direction review: every five closed batches, a reviewer without context judges whether the project is heading for its goal

Tracking the backlog says whether tasks move forward, not whether they
serve the project's goal. A new skill, `socle-direction-review`, laid by
the installer, holds the direction review: a reviewer without context
receives its file (`socle direction`: the window since the last review,
what changed in the backlog since then, the files where the project
writes its goal, the commands for the rest),
judges whether the effort goes towards that goal, and the substance, then
returns at most three suggestions, with their evidence, that the human
keeps or sets aside. The review's journal entry carries the
`direction-review` field (`revue-de-cap`), the highest batch of the
backlog; the state counts the batches closed beyond it, and says the
review is due at the rhythm of `[direction_review] every_batches` in the
guardrails, 5 by default. With no review in the journal, all closed
batches count: a project that already has five sees it due as soon as it
updates. Raising it requires a validated request.

To do: when the state says the direction review is due, hold it, when the
batch closes, with the `socle-direction-review` skill, before announcing
the next one. A project that already held a direction review of its own
first records the last one in the journal, with the `direction-review`
field of the highest batch at the time: the count starts from there.

## 2026-12-20-g — The roadmap pasted into the conversation comes in a block marked `diff`, unwrapped, which a phone scrolls

On a phone, the app rewrapped at about 34 characters the code block
marked `text` where the agent pastes the roadmap; it scrolls a block
marked `diff`. The output of `socle roadmap --format markdown`, which the
agent pastes into the conversation and the CI puts in its summary,
therefore comes in a block marked `diff`, each entry on its line,
unwrapped; a milestone's needs stay 3 spaces in, under the bracket of its
count. No line in it starts with a mark that the `diff` rendering
colors. The terminal rendering keeps its 48 characters. The end of turn
recognizes the pasted output unwrapped or wrapped at 48, but no longer
the one wrapped at 34.

To do: nothing.

## 2026-12-20-f — The roadmap pasted into the conversation wraps at 34 characters, each continuation under its column

On a phone, the app does not scroll the code block where the agent
pastes the roadmap: it cuts each line at about 34 characters, and the
rest of the line starts again at the far left, under the number or the
mark. The output of `socle roadmap --format markdown`, which the agent
pastes into the conversation and the CI puts in its summary, therefore
wraps by itself at 34 characters, each continuation under its column; a
milestone's needs come 3 spaces in, under the bracket of its count,
instead of aligned under its title. The marks ▶ and ✓, which a phone
draws wider than one character, count as two. The heading stays on its
line. The
terminal rendering keeps its 48 characters. The end of turn recognizes
the pasted output wrapped at 34 or at 48, but no longer the one that did
not wrap.

To do: nothing.

## 2026-12-20-e — The end of turn recalls the link of a branch to delete and of a file that “For you” names; `socle url --edit` gives the edit page

The agent's recap gave the human a branch to delete without the
repository's branches page, or a file to set without its link: the human
looked for them on GitHub. The end-of-turn link check now reports, in the
“For you” part of the last message, a branch given to delete without the
branches page (`<repo>/branches`), which it gives, and a tracked file
named without an address that carries its path. Like the other link
findings, they do not restart the turn: the human reads them, and the
agent receives them at its next tool call. `socle url --edit <path>`
gives the edit page of a file on the default branch,
`<repo>/edit/<branch>/<path>`, and refuses a file that branch lacks.

To do: nothing.

## 2026-12-20-d — The scheduled handoff no longer stops on a batch that awaits only its delivery

`socle handoff write --scheduled` refused to schedule the next session
when the next batch had no ready task, even when all its tasks were
closed and it awaited only its review and delivery, or when a task was
ready outside it. Conversely, without a batch, a task ready for the
human (`pour : humain`) was enough to let it start. The bound now
counts what the agent carries on without the human: a task of the batch
to resume, the batch whose every dependency is closed, or a task ready
outside it that is not the human's. The refusal's message does not
change.

To do: nothing.

## 2026-12-20-c — Under the merge by the agent, the session that resumes on another's branch merges its own pull request, which carries the other's

When the handoff is on another session's branch and the policy lets the
agent merge, the guard's steps (`socle handoff check`) said to first
merge the other's pull request "if the session's GitHub tool can", which
the hook never allows in a cloud session, then handed the merge back to
the human. They now tell the session to open its own pull request, which
carries the other's commits, and to merge it under the conditions of the
merge by the agent; GitHub then counts the other as merged. The
`socle-handoff` skill says it again. Without the merge by the agent,
nothing changes.

To do: nothing.

## 2026-12-20-b — A resumption the human asks for archives the chain that wrote the handoff

Until now, only the session woken by its scheduled handoff archived the
finished sessions of its chain. When the human asks for the resumption
in a new session, the handoff guard (`socle handoff check`) reads the
session that wrote it in the `Claude-Session` trailer of its commit, and
its steps have that session archived, if it is not working and has
nothing unpushed, then its creators. Without that trailer, nothing
changes.

To do: nothing.

## 2026-12-20-a — The roadmap pasted into the conversation no longer wraps

The output of `socle roadmap --format markdown`, which the agent pastes
into the conversation and the CI puts in its summary, no longer wraps
at 48 characters: each entry holds on its own line, its indents kept,
which a phone app scrolls, instead of cutting it a second time under an
indent. The terminal rendering keeps its width. The end of turn
recognises the pasted output, with or without line breaks.

To do: nothing.

## 2026-12-19-d — A handoff no longer schedules a session at the end of the platform's lineage

Each session a scheduled handoff creates is one more step in the
platform's lineage, which is bounded (`lineage` of `get_session`:
`depth`, `limit`, 8 that day). The session created at the end of the
lineage could neither arm its resumption wake-ups nor hand over, and
nothing said so beforehand; a message from the human, which resets the
chain to 0, does not reset the lineage. The `socle-handoff` skill makes
it a bound: the session whose next one would be at the end of the
lineage schedules nothing, and its recap says to ask for the resumption
in a new session, which starts again at 0.

To do: nothing.

## 2026-12-19-b — A ruling made "for now" no longer sets a subject aside by itself, and "For you" never carries a proposal the human may ignore

Two more rules in the socle section of `AGENTS.md`. A ruling of the human
made "for now", or under a condition they judge, does not by itself set
aside a subject that comes back: the question goes back to them, instead
of the agent settling it on an old ruling. The `For you:` line of the
recap never carries a proposal the human may ignore; what the agent will
do of its own accord goes under `Next:`. To keep the section's size,
three details that a check or another rule already states leave it: the
content of a skill's `description` header, the memory fact that records
the choice of one pull request per task, and the low-priority task a
batch may take.

To do: nothing; the update lays the section down again.

## 2026-12-19-a — A link the human will not be able to follow no longer re-runs the turn: the agent receives it at the next turn

The end of turn re-ran the turn for any link of the last message the
human would not be able to follow (a missing path, a relative link, a
file not pushed yet) and for any pending request cited without its link:
a whole turn read again for a defect of form. When no other check re-runs
the turn, it now tells these links to the human in its message, keeps
them for the session in the trace folder (`.socle/trace/liens/`, which
git ignores), and the pre-tool hook gives them to the agent, joined to
the result of its next tool call, once, never to a subagent. The agent
gives them again, fixed, in its answer. When another check re-runs the
turn, they join its reason, as before. No Claude Code setting changes.

To do: nothing; a link finding that arrives joined to a tool result is
fixed in the next answer, without repeating the rest.

## 2026-12-16-l — A scheduled handoff takes the departure time the human asks for

`socle handoff write --scheduled` always computed the departure time:
when the human asked for another time (“after the reset”), the handoff
and the guard stated the computed time, and the agent scheduled the
session by hand, at another. `--start <time>`, in seconds since 1970 or
as an ISO time, in UTC, writes the requested time as the departure,
without computation; the guard prints it with the name of the session
at that time. A past time is refused. The `socle-handoff` skill says
so.

To do: nothing.

## 2026-12-16-k — A kept, contained branch with no commit on a third-party path comes back to the human

`[human] keep_branches` kept a branch by its name alone: a branch of a
session of the project pushed under another agent's prefix, already
contained in the default branch, never came back to the human as one to
delete. The state now tells them, when the project declares third-party
paths (`[thirdparty] paths`) and no commit of the branch's own touches
them; a kept branch that touches one stays silent, and the agent never
deletes a kept branch.

To do: nothing; with no third-party path declared, a kept branch stays silent.

## 2026-12-16-j — Two milestones of the same rank no longer ask for their order

Two milestones to which the human had given the same rank, to carry
them out side by side, were still reported as ranked by their number,
in the state (“ask the human for their order”) and in the roadmap. The
same rank set on both is an order given: they are no longer reported.
Two milestones without a rank still are.

To do: nothing.

## 2026-12-16-i — The request contract only takes the skeleton's gaps for gaps

The request contract took any text between angle brackets that holds a
space, such as “<the current batch>” written by the author, for a gap
of the template, and an example identifier such as `L-NNNN` for an
identifier to describe under “Cited elements”, when a pattern of the
project matched it. It now refuses only a gap of the skeletons of
`socle new request` and of the questions, in French or in English, left
as is; an identifier whose digits are replaced by a repeated letter has
nothing to describe.

To do: nothing.

## 2026-12-16-h — Numbered ranks in a code block do not copy the roadmap

The end-of-turn check took the numbered rank lines of a code block, a
text to copy whose numbered findings named three milestones, for a
copied roadmap, and required the roadmap to be pasted. It now reads
these lines only outside code blocks; outside a block, three steps
named on numbered ranks are still refused, as is a line that carries a
progress count.

To do: nothing.

## 2026-12-16-g — Protected files awaiting a request are stated in one line

While a request for protected files was pending, each commit and each
push printed one line per pending file, some forty after an update of
the socle, under which the actual refusal had to be found.
`protege.fichiers` now states them in one line per request: their
number, the request and the first of them; their list stays in the
request. Another refusal is still stated on its own line.

To do: nothing.

## 2026-12-16-f — A commit kept by a cite/* tag of the origin is found

In a cloud session, `memoire.references` refused a commit that only a
`cite/*` tag of the origin keeps: the clone does not fetch these tags,
and the check only fetched the heads of pull requests. It now also
fetches the origin's `cite/*` tags before calling a commit absent; a
commit that nothing keeps is still refused.

To do: nothing.

## 2026-12-16-e — The hook refuses a wait run in the foreground

A wait loop run in the foreground, on a CI, a run or a file, held back a
message from the human for as long as it lasted. The pre-tool hook now
refuses a `while`, `until`, `for` or `select` loop that sleeps at least
20 seconds written as a number, `gh run watch` and `gh pr checks
--watch`, run in the foreground; it says to run them again in the
background, or to follow their condition with the `Monitor` tool, then
to hand back control. The same command in the background, a short retry
loop and a loop with a computed delay pass. The `socle-batch` and
`socle-handoff` skills say to wait in the background, control handed
back.

To do: nothing.

## 2026-12-16-d — A relayed message from the human resets the chain to 0

The chain of scheduled sessions only counted a message the human wrote
in the session itself: their answer given in the previous session, and
relayed by it, left the session believing the bound reached, and the
follow-up was not scheduled. The `socle-handoff` skill and the guard's
"Chain" step now also count a message from the human relayed word for
word by another session, or written in the previous session since the
handoff.

To do: nothing.

## 2026-12-16-c — A request is written in one go

The hook judges a whole request at each write: filled in section by
section, it was refused as long as another kept its template. The
`socle-request` skill now says to fill in its eight fields in one go,
all the sections at once.

To do: nothing.

## 2026-12-16-b — A session outside any batch is named without the batch in progress

`socle session-title` put the batch in progress in a session's name,
even when another session was running it, and nothing named a session
outside any batch. `--batch none` now names a session without a batch
or a batch's subject; the `socle-update` skill has the session of an
update of the socle named this way, in a cloud session, once the
installer has run.

To do: nothing.

## 2026-12-16-a — The update of the socle facing another session's pull request

The `socle-update` skill started the update from the branch of the open
pull request, whichever it was; another session's, on whose branch a
cloud agent cannot push, stopped it halfway. It now tells the session's
pull request, or the one its handoff made its own, from another
session's: facing the latter, the agent asks the human at once, to merge
it first or to open a pull request for the update alone, on a new branch
from the default branch.

To do: nothing.

## 2026-12-15-e — The socle-update skill runs the update of the socle

Updating the socle required a prompt written for the project, which
repeated the steps and the release notes. The socle lays one more
skill, `socle-update`, which the agent loads when the human asks to
update the socle: the procedure, the same for every project, from the
clone of the public repository to the pull request and its report,
without repeating any note, which the installer prints. The socle's
section of `AGENTS.md` names it, and the guide gives the sentence to
say.

To do: nothing; the next update is asked for with "update the socle".

## 2026-12-15-d — The resumption turns the project's finished sessions to ✅

A cloud session that ends waiting for the human keeps ✋ in its name, or
▶️, even after a following session has resumed the project: none
corrected it. When the repository's address can be deduced
(`[human] repo_url` of the policy, otherwise the `origin` repository),
the guard of an accepted resumption prints one more step: in a cloud
session, turn to ✅, among the account's ten most recent sessions, those
whose name starts with ✋ or ▶️ and carries the repository, other than
itself, not archived, not working, those waiting for the human
included, that no scheduled task targets, each once the address is read
in its sources; the rest of the name does not change. Ten are enough: a
hundred listed sessions cost about 18,600 tokens at each resumption; an
older finished session keeps its sign.

To do: nothing; the guard says so at the next resumption.

## 2026-12-15-c — The cloud session is named from its first turn

The `socle-resume` skill had the session named at the end of every turn
that acts: a long first turn stayed unnamed while it lasted, and a turn
the human interrupts never named it. The first turn that acts now names
it at its first action, status ▶️
(`socle session-title running "<subject>"`); every turn that acts still
renames it when ending, with its status, batch or subject changed.

To do: nothing; the update puts the skill back.

## 2026-12-15-b — The end of turn says when changing sessions pays

A session whose context has grown a lot rereads all of it at each call,
and nothing said its size: in one project, a session beyond 395,000
tokens handled a new round of feedback in place. The end of turn now
reads, in the transcript, the context of the first and the last call;
when a turn of work of 40 calls would reread more there than a new
session, what the latter would reread to resume deducted, beyond the
5 million tokens of the handoff and the resumption, it tells the human
at each turn, and the agent once per session, without making it repeat
its recap. The `socle-batch` skill states the same criterion at the
start of a turn that resumes an open batch on a message from the human;
three of its indications move elsewhere unchanged: the command that
repairs an identifier taken twice, to the memory check's refusal; the
windows' `utilization`, to the help of `--usage`; the reason to read the
context in the transcript, to the guide.

To do: nothing; the update puts the skill back.

## 2026-12-15-a — The end of turn refuses a message written mostly in another language than the project's

The socle section wants messages and recaps in the project's language,
even when the tool prompts in another one; in one project, an agent wrote
several recaps in English, only their "Pour toi" and "Ensuite" lines in
French, and the end of turn let them through. It now judges the language
of the prose of the last message, outside code blocks, inline code,
quotes and links, by its function words, beyond about twenty: written
mostly in another language, it refuses once, and asks to say the message
again in full in the project's language. A short message, or one made
mostly of code and quotes, passes as before.

To do: nothing.

## 2026-12-14-k — The session woken by its scheduled handoff archives the finished sessions of its chain

Each scheduled handoff creates a new session, and nobody archived the
old ones: the human's list of sessions grew with all of them. The
"Chain" step of the resumption, which the guard prints, now has the
session woken by the scheduled task archive the finished sessions of
its chain, from creator to creator up to the first one already
archived, skipping those that work, wait for the human, have unpushed
work or that a scheduled task targets; it keeps itself, and the recap names them.

To do: nothing.

## 2026-12-14-j — How to stop the scheduled session goes under "Next", never under "For you"

`socle-handoff` had the recap give the link of the scheduled session,
its time and how to stop it, without saying where: recaps put it under
"For you", as a step to take. Step 3 of "Scheduling" now says that
`Next:` gives them, never `For you:`.

To do: nothing.

## 2026-12-14-i — The session that a scheduled handoff creates no longer reports back to its creator

The platform has any session created by `create_session` report back to
its creator, unless told otherwise: after a handoff, the creator is
done, and that message woke it up for nothing, its whole context read
again, some 4 dollars at public prices on each handoff in a measured project. The
guard of a scheduled handoff now prints, after the name of the session
to create, `instruction:` the text that `socle-handoff` passes to it as
`append_system_prompt`: not to report back, its work being read in the
memory and in its recap.

To do: nothing.

## 2026-12-14-h — The name of a cloud session gives its status, its time, its repository, its batch and its subject

Among the human's sessions, which mix several repositories, the name of
a scheduled session no longer changed after its creation, and the ones
they open were called "Resume". `python3 .socle/socle session-title
<status> [subject]` now computes the name
`<status> <DD/MM HH:MM> · <repository> · <batch> · <subject>`: four
statuses, what the human has to do (⏳ `scheduled`, ▶️ `running`,
✋ `yours`, ✅ `done`, with `--next` for `→ <time>` of a scheduled
follow-up), the session's start time read in its transcript, the batch
in progress, or the last one closed since that start, and its subject. The guard of a scheduled handoff prints the
⏳ name of the session to create (`title:`), which `socle-handoff`
passes to `create_session`; `socle-resume` has the session named at the
end of each turn that acts. The time is read in the time zone of
`[sessions] timezone` of the guardrails, a free setting; without it, the
machine's, UTC in a cloud session.

To do: write in `.socle/guardrails.toml` the `[sessions]` section, with
`timezone` set to the human's time zone, an IANA name
(`timezone = "Europe/Paris"`, for example), if it is known; otherwise,
ask them.

## 2026-12-14-g — The update and the state give the last release note of the engine copy

The engine's version does not move from one distribution to the next
while the socle is under construction: an update that brought
twenty-eight notes announced itself with the same version on both sides of its arrow. The
update line now names, next to each version, the last release note of
the previous copy and that of the new one (“no release notes” for a copy
that had none), and `socle state` gives, on its “engine” line, the
version and the last note of the copy in place.

To do: nothing.

## 2026-12-14-f — The request that approves an update gets its fingerprint lines from an option

The request that approves an update's protected files, in a cloud
session where the human has no terminal for `socle approve`, was filled
in by hand: one line per file, its path and its fingerprint, extracted
from `socle check`. `python3 .socle/socle new request "<decision>"
--protected` now writes them into “Cited elements”, one per protected
file changed since the last commit that nothing validates, with the
fingerprint the check expects, or the word “deleted”. With no file to
approve, the command refuses and writes nothing. The `socle-request`
skill and the guide say so, and the “What now” step that tells the
approval in a cloud session names the option, then gives its three cases
each on its own sub-point: the default branch that requires the socle CI,
the one that does not, the session that had to add the socle's
repository.

To do: nothing.

## 2026-12-14-e — The pre-push hook no longer runs the adapter steps for a range that changes only the memory

The pre-push hook ran the adapter's fast steps on every push, even when
what was leaving changed only the memory: minutes of compiling and
testing for the mere removal of a handoff, or for an update's request.
When each commit of the outgoing range changes only files of the
memory, which the steps do not read, it no longer runs them and says so
in one line: the code that leaves is the one the remote branch already
holds, or, for a new branch, the base and the origin's other branches:
a cloud session starts its branch from the previous session's. A commit that also changes another
file, or a merge that changes one, makes them run as before. The socle's
checks are judged there as before, and CI redoes everything.

To do: nothing.

## 2026-12-14-d — The guard no longer refuses the resumption of a clone behind its branch whose handoff was rewritten

A clone left on an old commit of its branch, its handoff pushed then
rewritten since on the origin by `socle handoff write`, saw the guard
refuse its resumption: “this clone's handoff, written at …, is not
pushed”, while nothing was left to push. The clone's handoff now also
counts as pushed when the commit that wrote it is on a branch of the
origin, and the guard judges the most recent handoff of the origin. A
handoff that no branch of the origin carries is still refused, as is a
local commit after it.

To do: nothing.

## 2026-12-14-c — The state gives to delete a branch whose content is already in the default branch

A branch whose commits are missing from the default branch, but whose
every changed file is already there, identical, brought by another
commit (a squash merge, a redone commit), only reached the human after
seven days, as inactive, “to deliver or delete”: up to them to check
that nothing was lost. The state now gives it to delete at once, saying
that only its own commits are lost with it; a branch of which the
memory cites a commit only it keeps stays to examine. `socle
prune-branches` does not delete it: deletion by the agent is still
judged on commits.

To do: nothing.

## 2026-12-14-b — A branch the origin refuses to delete reaches the human only once

In a cloud session, the origin refuses `socle prune-branches` the
deletion of the previous session's branch; the state then gives it to
the human. The socle section of `AGENTS.md` also asked for a `for :
human` need for that action: “what is up to the human” counted two for a
single gesture. The line `socle prune-branches` prints for a refused
branch now says that no `for : human` need is to be written, the state
already giving it to the human. The kept reason of the refusal
loses git's negotiation line (“fatal: --negotiate-only needs one or more
--negotiation-tip=*”), which said nothing about the refusal.

To do: an open `for : human` need that only asks to delete a branch the
state already gives to delete is closed (`python3 .socle/socle close
<ID>`).

## 2026-12-14-a — The link check drops the query of a relative link

A relative link followed by a query (`image.gif?v=de0fc1f5`, so that an
image changes address with its content) was reported dead by
`memoire.references` although the file existed: the check looked for a
file named with the query. It now drops it, like the anchor; a `?` in a
file name is written `%3F`.

To do: nothing.

## 2026-12-07-p — The installer sets the whole automatic compaction window of each 1M model

Claude Code bounds a session's context to 400,000 tokens by default and
compacts it before: in an equipped project, in the middle of a batch,
where a summary loses what the memory has not received yet. The
installer now sets in `.claude/settings.json`, for each 1M model that
sessions use, fallback models included (Claude Fable 5.2, Opus 5.5 and
5, Sonnet 5.5 and 5, Haiku 5.5),
`modelSettings.<model>.autoCompactWindow = 1000000`, without touching
the other settings. A window that the project chose itself is kept, and
the installer names it. The file is no longer rewritten when its content
does not change: its form stays the human's. The list of models follows
each version of the socle.

To do: `.claude/settings.json`, a protected file, changes at this
update: count it among the protected files the human approves. If the
installer says the project sets the compaction window itself, tell the
human: a session compacts there before its model's whole window, and
only they change this setting.

## 2026-12-07-o — A subagent that an interruption by the human stopped is relaunched without asking them

When the human interrupts a turn to answer, the subagents started in
the background stop with it, and the agent asked whether to relaunch
them. The `socle-batch` skill now says so: a subagent stopped this way
is continued by a message, or relaunched, without asking, since
interrupting to answer does not stop the work, which is still due;
only a “stop” from the human abandons it.

To do: nothing; the `socle-batch` skill the installer puts back says so.

## 2026-12-07-n — `socle consumption` prints its refusals and closed windows at zero

The command left out the “PreToolUse refusal” and “Stop refusal” lines
of a day without refusals, and the table of five-hour windows closed by
a refusal when none had been: a measurement that read them could not
tell whether their absence meant zero. Each measure now reads, zero
included: each day read carries one line per known kind of what the
socle injects, its two refusals included, and its number of subagents at
once; the table of closed windows is always printed, “None over the
period read.” under its title when it is empty; the start hook's whole
output, the review file and the messages typed during a limit also state
their absence.

To do: nothing.

## 2026-12-07-m — `tests.attendus` no longer counts a test's documentation among its changed values

The check warned that a value had changed outside the assertions, and
that changing it required human validation, when only the
documentation opening a test's body changed: the string alone on the
first line of its body, when the adapter did not already remove it as a
block comment (a string between `"`, for instance, or between triple
quotes with a Python adapter without `block_comment`). That
documentation asserts nothing: it no longer counts. Every other literal
of the test counts as before.

To do: nothing.

## 2026-12-07-l — The socle's section of `AGENTS.md` refers a resumed handoff to its guard's steps

The section said that a session started from a handoff its guard
accepts continues on the previous session's open pull request, which
becomes its own. On another session's branch, where it does not push,
the guard says otherwise: merge that pull request first, or wait for its
merge, or, with no open pull request, open its own. The section now
refers to the guard's steps, which say which pull request becomes its
own.

To do: nothing; the installer updates the socle's section of `AGENTS.md`.

## 2026-12-07-k — The session chains the next batch or tidies up according to its size, no longer under 150,000 tokens of context

The `socle-batch` skill and the guide had the next batch chained as
long as the conversation stayed under 150,000 tokens of context. The
threshold ignored the batch's size: a small batch costs less to run in
a long context than a new session's resumption, and a large batch,
more. The session now chains as long as (C − B) × N stays under
5 million tokens: C, its conversation's context, read under Claude Code
in the session's transcript; B, the one at which it started its first
batch; N, the estimated number of model calls of the next batch. A
batch's closure notes that number, on which the next one is estimated.

To do: nothing; the skill's protected copy is updated with the installer.

## 2026-12-07-j — `verify --fast` also judges the range the push will send

The pre-push hook judges, besides the work against the default branch,
the outgoing range from the remote branch's commit. The fast check did
not: a check that compares with a base (a journal entry pushed then
retouched, a directive cited without its fingerprint in a commit already
pushed) passed `verify --fast` and was refused at push time, after the
commit. `verify --fast` now also judges that range, from the same-named
branch on `origin` to the working tree: the refusal shows before the
commit that would carry it.

To do: nothing.

## 2026-12-07-i — On another session's branch with no open pull request, the resumption opens its own

When the handoff is carried by another session's branch, the accepted
guard said to open no pull request before the merge of the other
branch's, which “For you” asked of the human. With no open pull request
on that branch, the session waited for an impossible merge. The guard's
steps, and the `socle-handoff` skill, now say both paths: the other
branch has an open pull request, the session waits for its merge; it has
none, the session opens its own, which also carries the other branch's
commits, and runs `prune-branches` after its merge.

To do: nothing.

## 2026-12-07-h — A directive filed in the journal no longer gets its copy refused

`socle archive` files a lifted directive in the journal with its exact
text. When that text, over 200 characters, came from an entry of
another journal file, `docs.copie` refused the filing, with no way out:
the journal is append-only. In the journal, the quoted lines (`>`) of a
filed directive are no longer judged, as in the directives file; the
rest of the directive and of the journal is judged as before.

To do: nothing; a lifted directive left in the directives for this
refusal is filed by the next `socle archive`, at a batch's closure.

## 2026-12-07-g — `socle new journal` keeps the margin of a filled entry

`socle new journal` placed the entry in the month's file as long as its
skeleton and 2,000 bytes fit there: the filled entry went past it, and
the budget refusal came at the commit, on an entry already written. The
margin is now 8,000 bytes, the budget of a backlog entry: under the
80,000-byte budget the installer sets, a journal file moves on to the
next one a tenth from its end.

To do: nothing.

## 2026-12-07-f — A milestone carries a rank; two milestones ranked by their number are said

Two milestones that no `after` ordered were ranked by their number,
silently: the roadmap showed that order as decided, and it chose the
next milestone. A milestone now carries a rank, `rank: 1`, that the
human sets: between two milestones that no `after` orders, the smaller
rank goes first, then a milestone that has one, without either blocking
the other; the next milestone and the roadmap follow it. Two milestones
that follow each other with no `after` or rank between them, the state
and the roadmap say they are ranked by their number.

To do: nothing; when the state says milestones are ranked by their
number, the agent asks the human for their order.

## 2026-12-07-e — The ready task says its need

A ready task was shown by its title alone: what it served was not said.
The state adds its open need to each “ready task” line (“(need B-NNNN)”,
before a high priority). With no batch in progress, the roadmap shows it
under “Now” like a task of a batch: a “need:” line then, indented,
“ready:”, followed by the number of the need's other ready tasks.

To do: nothing.

## 2026-12-07-d — The end of turn lets milestones named in prose pass

Without the roadmap's title line, the end of turn refused any last
message that named three of its steps, including an answer that
recommended an order of milestones. Only steps named on numbered rank
lines (`1. …`, `2) …`), the form of the output, now count; a message
that names them in prose passes. A `[1/4]` count next to an identifier
is still refused.

To do: nothing.

## 2026-12-07-c — The end of turn warns of a handoff made stale

A commit pushed after a handoff, without rewriting it, made it stale
without a word, and the next session's guard refused it: a lost
resumption. The end of turn now warns the human, without refusing
anything, when the remote branch of a waiting handoff carries commits
pushed after it, and states the way: rewrite the handoff (`python3
.socle/socle handoff write`) in a pushed commit, then run the guard
again (`python3 .socle/socle handoff check`).

To do: nothing.

## 2026-12-07-b — The resumption follows the guard without loading the socle-handoff skill

On a request to resume, the agent loaded the whole `socle-handoff`
skill, then read its session's events again and listed its wake-ups.
The socle section of `AGENTS.md` now has it run `git fetch --prune
origin` then `python3 .socle/socle handoff check`, and follow the steps
the guard prints; the skill is loaded only on a refusal of the guard, or
to write a handoff. A session woken by its scheduled handoff arms its
resumption wake-ups on the times the guard prints, without reading the
events again, and does not list the wake-ups at its first turn (skill
`socle-resume`). Two sentences of “Delivering the work”, which the
`socle-batch` and `socle-review` skills already state, leave the
section.

To do: nothing; the installer puts back the `AGENTS.md` section and the
two skills.

## 2026-12-07-a — The accepted guard prints each step of the resumption

Accepted, `socle handoff check` printed only the first commit and the
chain: the new session loaded the `socle-handoff` skill to learn the
rest. It now prints, under “Resumption steps:”, each step, numbered:
first read what changes in the instructions, skills and hooks when the
local head is behind the handoff; what becomes of the pull request,
depending on the branch the session is on (its own, the default branch,
or another session's, where it does not push); the first commit;
`python3 .socle/socle prune-branches`; the chain; and, for a scheduled
handoff, the times of the resumption wake-ups, on the resets it
carries that are still to come.

To do: nothing; the resumption follows these steps.

## 2026-12-06-e — The cost of a batch straddling two windows is said to be unknown

`socle start` and `socle close --usage` took only the usage of each
window: a batch run over several five-hour windows recorded the gap as
its cost (“+57 points”), wrong in the journal and in the estimate of a
scheduled session's start. Each percentage can now carry its window's
reset, as for `handoff write` (`--usage
26@1764370800,40@2026-12-01T08:00:00Z`), noted on the entry's line
(`26% @ 2025-11-28T23:00:00Z`). Two noted resets that differ make that
window's cost unknown, which closing says and the estimate leaves out;
without a reset, nothing changes.

To do: nothing; the `socle-batch` skill the installer puts back says to
give the reset when starting and closing a batch.

## 2026-12-06-d — A next milestone with nothing ready and nothing awaited is flagged

When no need of the next milestone had a ready task nor anything awaited
from the human, the state said “what falls to the human: nothing”, and the
roadmap showed under “Now” a ready task of another need: the agent ran
batches outside the milestones, and the human was not asked. The state now
flags it, and so does the roadmap with no batch in progress, before the
ready task: “JA-NNNN: nothing ready,
nothing awaited — split its needs, or ask for what is missing”. A ready or
in-progress task of one of its needs, a request it waits on, or an entry
for the human or blocked silences it.

To do: when the flag shows, split the milestone's needs into tasks, or
make the request for what is missing.

## 2026-12-06-c — With no batch in progress, the state says so and gives the commands that start one

When no batch was in progress, the state said nothing about it, and the
agent looked for how to form one. When a task is ready, `socle state` now
says so under the backlog: “batch: none in progress”, with the command
that starts the next batch if it is formed, otherwise those that form one
and then start it (`socle new batch`, `socle start`).

To do: nothing.

## 2026-12-06-b — The socle section of AGENTS.md states the working language at its top

In a project written entirely in French, a session wrote its step
messages and recap in English, carried along by the tool's prompts, in
English: nothing in the instructions named the language. The socle section
of `AGENTS.md` now states at its top the language of messages, recaps,
requests and memory, that of the project's memory. To make room for it
under its budget, two sentences get lighter without losing anything: the
derived state no longer details what it prints, and the rest of the memory
is read “as soon as it is needed”.

To do: nothing; the socle section, regenerated by the installer, says so.

## 2026-12-06-a — The after of a new batch no longer names the previous batch by default

The `socle-batch` skill had the `after:` of a new batch list “the previous
batch and its tasks”; since closing refuses to close a batch before a
batch it waits on, a batch formed while the previous one was still
waiting (for a CI, for runners) could not be closed without rewriting its
`after`. The skill, and the skeleton that `socle new batch` lays down, now
say: its tasks, and an open batch only if it must be closed before it.

To do: nothing; the `socle-batch` skill the installer puts back says so.

## 2026-12-05-h — A handoff carried by another session's pull request has its way

When the guard accepts a handoff carried by another session's branch,
where the new session does not push (a cloud session pushes only to its
own), nothing said what to do with the previous session's pull request.
The `socle-handoff` skill says it: that pull request becomes its own;
the session merges it if the policy allows the agent to and the
session's GitHub tool can, under the conditions of `socle-batch` (CI
green on its head, review done, no request pending on its content), then
reruns the guard; otherwise, it starts its branch from that one, removes
the handoff there, and opens its pull request, or runs `prune-branches`,
only after the human merges the other one.

To do: nothing; the `socle-handoff` skill the installer puts back says
so.

## 2026-12-05-g — The resume wake-ups are removed at the end of a turn that waits for the human with no batch in progress; those of an archived session are disabled without asking

The two wake-ups of `socle-resume` remained from one turn to the next
until a session that hands over tidied up: a session that ended waiting
for the human kept its own, which fired days later in an archived
session, and the next session could only report them. A turn that ends
waiting for the human, with no batch in progress nor bounded wait, now
removes its own, and a turn arms them only when it leaves work to
resume (a batch in progress, a subagent or a background command, an
awaited CI); on a wake-up that does not resume, the remaining wake-up is
removed likewise; those of an archived session of the same repository,
a session disables without
asking, and its recap says so. A waiting scheduled handoff is still
cancelled only at the human's request.

To do: nothing; the `socle-resume` skill the installer puts back says so.

## 2026-12-05-e — The handoff guard says when the previous session went on after its handoff without rewriting it

When another remote branch carried, after the handoff's time, commits
that touch the memory without being in its head, `socle handoff check`
refused saying “another session is working on the project”, even when
all those commits descended from the handoff's commit: the previous
session had gone on, on another branch or in the default branch after
the merge, without rewriting its handoff. The refusal of `socle handoff
check` without arguments now says so; parallel work, and the guard of
the resumption after a usage limit (`--ref`, `--head`), are still
reported as before.

To do: nothing.

## 2026-12-05-d — The scheduled handoff's week ceiling is set in the policy, up to no bound at all

`socle handoff write --scheduled` moved the next session's departure back
to the week's reset as soon as the week's usage plus the batch's
estimated cost passed 75%, with no setting: a departure five days later
for a few minutes' continuation, for a human who switches accounts
themselves when the quota runs out. The policy now sets this ceiling,
`[handoff] week_ceiling` (a percentage, from more than 0 to 100; 75
without the setting, as before); at 100, the week sets no bound. Any
other value refuses the scheduled handoff, saying so. The handoff notes
the ceiling the policy sets (`· week-ceiling : 100%`), `socle handoff
check` repeats it, and the reason of a week that moves the departure back
names the key. The policy templates carry it as a comment; the
`socle-handoff` skill, the guide and `FORMAT.md` state it.

To do: tell the human, in the update's recap, that the scheduled
handoff's week ceiling is now set in the policy (`[handoff]
week_ceiling`, 75 by default; 100: the week sets no bound), useful if
they switch accounts themselves when the quota runs out. The policy is
theirs alone: they write the line and approve it like any protected
change; the policy diff, at this update, shows the template's commented
lines.

## 2026-12-05-c — The end of turn no longer requires the roadmap after a batch closure undone within the turn

After `socle close` of a batch, the end of turn required the roadmap even
when the closure had been undone before the end of the turn (the batch
file restored, pending review). It now judges the batch's status in the
tree: a batch no longer closed requires nothing.

To do: nothing.

## 2026-12-05-b — Lines starting with `#` in the body of a commit message given by `-m` or `-F` no longer get the push refused

With `git commit -F` or `-m`, git keeps lines that start with `#`;
prepare-commit-msg took them for comments and put the `Socle-Hooks`
trailers before them, and `hooks.trace` refused the push for not finding
them in the last paragraph. A given message now keeps its lines in place,
trailers at the end; under the editor, only git's comments at the bottom
stay below them.

To do: nothing.

## 2026-12-05-a — The review brief no longer calls changed, nor quotes as text, a binary file that an in-session decision approves

`socle review` read the file an in-session decision approves as text in
the tree, line endings translated, and untranslated at the batch's base:
an identical binary (an image) was said to be changed by the batch,
quoted as text, its size wrong. It now compares the bytes, and of a
binary gives only the path and the size.

To do: nothing.

## 2026-11-30-d — An equipped project replaces its adapted adapter through the installer, under a validated request that cites its fingerprint

Run again on an equipped project with `--adapter <file.toml>`, the
installer kept `.socle/adapter.toml`, which the project had adapted, and
said to propose the change to the human through a request; nothing then
made it, the agent never writing a protected file, and the human having
no terminal in a cloud session. It now replaces it with the given file
when a validated request cites its path and that file's fingerprint, the
one that `protege.fichiers` would accept. Without it, it keeps it, and its
`!!` line names each protected file to cite with its new fingerprint: the
adapter, and the socle's workflows generated from it when the replacement
changes them. With the request validated, the installer run again from the
project with the same `--adapter` (`python3 .socle/socle install --target
. --adapter <file.toml>`) replaces the adapter, and the lock does not
change. The guide says so, "Replacing the adapter".

To do: nothing; a project that keeps an adaptation for want of being able
to lay it can now propose it to the human this way.

## 2026-11-30-c — The body of a test with destructured parameters, like Playwright's, is read whole

In a brace block (`block = "braces"`), the body of a test began at the
first brace of its line. For `test('…', async ({ page }) => {`, that was
the one of `{ page }`, the destructuring of the fixtures that Playwright
requires: the body read came down to ` page }) => {`, and `tests.creux`
refused the test as without assertion, while it had some. Between
parentheses, a brace opened after `(`, `,`, `=`, `:` or `[` now opens a
value, not the body: a destructured parameter and its default value
(`({ a, b } = {})`), an object passed as an argument (the details of a
Playwright test, `test('…', { tag: '@fast' }, …)`), a type. The body of a
function passed as an argument follows `=>`, `)` or a word, as before. An
arrow without braces and without `;`, ending on its line
(`test('…', () => expect(x).toBe(1))`), is read as its whole statement:
it was read empty, or ran on into the next test.

To do: nothing; a test that `tests.creux` wrongly refused, or that an
exemption kept, is now read with its assertions.

## 2026-11-30-b — On the update of a project without a recognized manifest, the copied engine no longer makes Python detected

Without a recognized manifest (no `package.json`, no `pyproject.toml`, no
other), the installer concluded Python as soon as a `.py` file was in the
repository, those of the engine copied under `.socle/` included: on the
update of such a project, it announced “python (detected)” and laid
`.socle/adapters/python.toml` in a project that has no Python. It now
counts only the project's files, outside the socle, `.claude/` and the
third-party paths. An equipped project whose language nothing tells, an
adapter of its own, keeps its main adapter as it is on an update without
`--adapter`. The line that an adapter removed by hand leaves in the lock,
under `[installed]`, goes away on the next update.

To do: nothing; the lock, protected, changes on the update and is cited
in its request, with the other protected files it changes.

## 2026-11-30-a — Under a policy that allows the merge, the agent merges its pull request with `gh api`

A policy that removes the merge from the `[irreversible] tools` list let
the agent merge its pull request through its session's GitHub server
tool only; without that server, the agent's hook refused `gh api` with
`PUT` like any external action, and the pull request waited for the
human. Under such a policy, the hook now lets `gh api -X PUT
repos/<owner>/<repo>/pulls/<n>/merge -f sha=<head>` through, under three
conditions: the repository of the clone's origin, written out; a single
`sha` field, equal to the project's head commit; that commit, pushed by
this clone. GitHub then merges only the pull request whose head it is.
The refusal says which condition is missing. `gh pr merge`, any other
`PUT`, `PATCH` or `DELETE` through `gh api` and the merge under a policy
that does not allow it stay refused. The guide, “Merging by the agent”, and the
`socle-batch` skill say so.

To do: nothing; the update copies the engine, and the `socle-batch`
skill is a protected copy, in the installer's request.

## 2026-11-29-f — The roadmap is judged under its title line: its whole output, not a summary

The end of turn refused a roadmap copied in another form than its output,
but judged nothing more as soon as the message carried its title line
(“The roadmap of <project> — <day>”): the title followed by a summary
passed. It now requires, after that line, the whole output of
`socle roadmap`, as the command computes it at the same moment, with or
without `--all`; what follows it, a summary included, is not judged. A
summary, a cut output, or that of a memory changed since, is refused once
(`Stop:feuille-resumee` in the hooks log), like a copied roadmap; the
message that pastes the output need not repeat the recap. The
`socle-batch` skill has the closing recap of a batch paste the whole
output of `python3 .socle/socle roadmap --format markdown`, run when giving
it.

To do: nothing; the update copies the engine, and the `socle-batch` skill
is a protected copy, in the installer's request.

## 2026-11-29-e — The question of intent is understood without the code, and a reversible choice of approach falls to the agent

The `socle-request` skill, section “A design to settle”, asked the question
of intent for the need as the agent understands it, the choice that remains
and its recommendation, without saying that it must stand on its own: the
human received questions that assumed the code or the agent's reasoning,
and choices of approach the agent could make alone. The skill now says that
it asks only for the intent, what the human wants to obtain, and says what
happens today, in words understood without the code or the agent's
reasoning; a reversible and measurable choice of approach is not asked
there, it falls to the agent, which writes it as an ADR.

To do: nothing; the `socle-request` skill is a protected copy, in the
installer's request.

## 2026-11-29-d — Under Python 3.11, a Python project with no test warns, as under 3.12

Under Python 3.11, `unittest` succeeds on an empty test folder (“Ran 0
tests”, exit code 0), where 3.12 and later fail on “NO TESTS RAN”: `verify`
said `verify.tests ok` there instead of warning that no test exists yet.
The `python` adapter now also recognizes “Ran 0 tests”, and `verify` reads
the pattern of a project with no test (`no_tests`) whether the command fails
or succeeds.

To do: nothing; the update copies the engine, and the `python` adapter of a project that has not adapted it.

## 2026-11-29-c — An agent commit from git revert, cherry-pick or merge is judged at commit, and a merge against its base after the merge

`git revert`, `git cherry-pick` and `git merge` do not run the
pre-commit hook, nor, except `git merge`, commit-msg: a defect they brought was seen
only at push, and a revert's commit took the pass of the agent's filter
that the next commit expected. The pre-commit hook now records what it
judged of an agent commit; prepare-commit-msg judges the one it did not
see go by, the same way (the one-commit-per-command rule, the quick
checks), then its message as commit-msg does, except for `git merge`.
Refused, the commit leaves its changes in the index: `git commit`, in a
separate command, resumes it, then, in a series of commits, `git
cherry-pick --continue` or `git revert --continue` resumes the next ones.
During a merge, the index is judged against the base
the merge commit will have, not the one before the merge, which wrongly
refused merging the default branch into a branch started earlier. The
commits `git rebase` replays, which prepare-commit-msg does not judge,
and those of `git am` are still judged at push. The
human's commits do not change.

To do: nothing; the git hooks call the engine, which the update copies.

## 2026-11-29-b — The socle's section of AGENTS.md says how to write a text that cites a protected path

The agent hook refuses an inline script whose text cites a protected
path, since it cannot tell where it writes, and its refusal gives the way:
the write tool. But nothing said it before the refusal, and the agent
that wrote a memory entry that way paid one refusal and one extra call.
The socle's section of AGENTS.md now says it, in “Never”, with writing
to a protected file: a text that cites a protected path is not written by
an inline script, but with the agent's write or edit tool. The hook does
not change. To make room for it, the section tightens without losing a
rule: the question widget is forbidden only once, in “Never”, and the
delivery says in one sentence that before its code, a need writes its
specification if it is not settled, its threat model if it adds or
changes a guardrail.

To do: nothing; the installer rewrites the section.

## 2026-11-29-a — The field of a refusal in the hooks log, copied into the memory, is no longer read as a reference

The local hooks log classifies each refusal by a `stage:check` field.
Copied into a memory entry, the git-pre-commit stage's
(`git-pre-commit:hooks.filtre`) was read as a commit reference, refused by
`memoire.references` (“is not a SHA”); between backticks, the field of a
check with a dot (`git-pre-push:docs.copie`) was read as a path in another
repository, warned as undeclared. From now on, a reference type
(`commit:`, `fichier:`, `file:`, `cmd:`, `url:`) opens only at the start of
a word: not after a letter, a digit, an underscore or a hyphen; and a
stage of the log (`PreToolUse`, `Stop`, `git-pre-commit`,
`git-commit-msg`, `git-pre-push`) is not a repository. A reference after a
space, a parenthesis or a backtick is still read and checked.

To do: nothing; a record of the refusals can quote their field as is.

## 2026-11-28-d — The scheduled handoff computes its departure time on the usage of the two windows and the measured cost of the last batches

The `socle-handoff` skill said that a scheduled session starts only if
its batch's estimated cost fits in what remains of the five-hour window
and of the week, but nothing checked it, and no batch cost was measured:
a session could start at 68% of the window and finish its batch at the
tidying-up threshold. From now on, `socle handoff write --scheduled`
requires `--usage <five hours>@<reset>,<week>@<reset>`, the usage of each
window in % (the `utilization` fraction the platform gives, times 100;
a fraction is refused), and computes the departure time
itself: the next minute if the usage plus the batch's cost fits under
90% of the five hours and under 75% of the week, otherwise the reset of
the window that blocks, plus five minutes; a batch that fits in no whole
window is refused. The cost is the largest of the last three measured
closed batches, or that of `--cost <five hours>,<week>`; without either,
the scheduled handoff is refused. The handoff writes its departure and
its figures on a second `>` line, and `socle handoff check` gives the
time to schedule (`run_once_at`), never in the past. The cost is
measured by a new command, `socle start <ID>`, which sets a backlog
entry in progress, and by `socle close`: with `--usage <five
hours>,<week>` (or `--usage unknown`), which they require of a batch,
they record `usage-start` and `usage-end` on its metadata line, and a
batch's closure prints its cost.

To do: at a batch's announcement, set it in progress with `python3
.socle/socle start L-NNNN --usage <five hours>,<week>`; at its closure,
`python3 .socle/socle close L-NNNN --usage <five hours>,<week>`, and note
in the journal the cost it prints. A batch already in progress at the
update closes the same way, its cost unknown. A scheduled handoff passes
`--usage`; as long as no closed batch is measured, it also passes
`--cost`, the batch's estimated cost in points of each window. The
scheduled task's `run_once_at` is the departure time that `socle handoff
check` prints.

## 2026-11-28-c — The end of turn refuses a roadmap copied in another form, and requires it after a batch is closed

The socle section of AGENTS.md and the `socle-batch` skill say to paste
the output of `socle roadmap`; an agent nevertheless summed it up its own
way, its steps reduced to their counts and identifiers, several on one
line: the human could neither read it nor steer by it, and had to ask
for the real one. From now on, the end of turn refuses a last message,
whether the agent acted or not, that gives the steps of the roadmap
without its title line (“The roadmap of <project> — <day>”): one of its
lines carries a progress count (`[1/4]`, `[ 0/2 ]`) with a backlog
identifier, or it names three of the steps numbered under “Next”. A
pasted output always passes, and so does a recap that names only the
next milestone. After `socle close` of a batch, a local mark
(`.socle/trace/lot-clos`) makes the next end of turn require the title
line in the last message, once, like the recap. The refusal says the way,
in one call: paste as is the output of
`python3 .socle/socle roadmap --format markdown`; refused for that alone,
the message that pastes it need not repeat the recap.

To do: when a batch is closed by `socle close`, and when the human asks
for the roadmap, paste as is the output of
`python3 .socle/socle roadmap --format markdown`, without summing it up.

## 2026-11-28-b — At the closing of a batch, the state asks to sort only the five oldest needs to place

When the reserve held many needs to place, the state asked to sort them all
at the closing of the next batch, a gesture bigger than the batch itself;
sorted together, they got the same `sorted` and came back as one block
fifteen batches later. Now, beyond five, the "needs to place" line of
`socle state` keeps the list, but asks at the closing of the batch only for
the five oldest (without a reason first, then by `sorted`, then by
identifier), and says how many wait for the next batches. Sorted five by
five, their `sorted` values are staggered, and they come back five by five.
The roadmap still counts everything to place, and closing a milestone still
requires the whole reserve sorted again.

To do: nothing; at the closing of a batch, sort the needs the state names.

## 2026-11-28-a — A need that never had a task closes “done” on its checked boxes, and the state calls “to close” only what `socle close` accepts

The socle gives rise to two kinds of needs without tasks: the wait, filed
as a `blocked` need that is lifted by closing it (note `2026-11-27-i`),
and the `for : human` need, closed on the human's word without a task
(note `2026-11-26-j`). `memoire.formes` nevertheless refused any “done”
need without a done task, and `socle close` with it: closing a lifted
wait cost a task written after the fact. From now on, a need that never
had a task closes “done” through `socle close`, on its “Satisfied when”
section, which has at least one box and all of them checked. A need that
had tasks keeps the earlier rule: closed, at least one of them done; all
abandoned, it is abandoned. A need without a task or a box is still
refused. `socle state` calls “to close” only a need that `socle close`
would accept: a need whose tasks are closed but with an empty box leaves
that list, and is again “to split”, or waits if it is blocked.

To do: a need without a task that you kept open for lack of a way to
close it, a lifted wait or a need for the human, its boxes checked,
closes with `python3 .socle/socle close B-NNNN`, in one step. A wait that
nothing lifts yet stays `blocked`, which takes it out of the needs to
split.

## 2026-11-27-l — The skills the installer lays down are back under 8,000 bytes, the cap that a project installed before 27 November keeps

An update keeps the project's guardrails, hence the cap of its skills,
8,000 bytes before the note `2026-11-27-a`. `socle-batch` and
`socle-request` had exceeded it (8,035 and 8,340 bytes): the commit of
an update's files was refused by `memoire.budgets`. Their sentences are
tightened, no rule lost, and each skill the installer lays down fits
under 8,000 bytes again.

To do: nothing.

## 2026-11-27-k — The reserve is sorted at three moments: a need is born placed, the state flags the need to place, and a milestone closes only over a sorted reserve

The needs in no milestone waited without a deadline: nothing placed them
in a step, nor sorted them. A need now carries, on its metadata line,
`reserve : <reason>` (`réserve` in French) and `sorted : L-NNNN`
(`trié`), the highest batch of the backlog at its last sorting; the
reserve is the open needs that no open milestone names in its `after`.
A `for : human` need is not sorted.

- At its birth: `socle new need "…" --milestone JA-NNNN` adds it at the
  end of the `after` of an open milestone, and `--reserve "<reason>"`
  writes its reason and its sorting; with neither, when a milestone is
  open, one line says how to place it. When a milestone is open, the new
  check `memoire.reserve` refuses a new need, or one taken out of an open
  milestone, that no open milestone waits on and that has no reason; a
  need from before is not refused.
- The signal: when a milestone is open, `socle state` names “to place”
  the needs of the reserve without a reason, or that fifteen closed
  batches have followed since their sorting, with the `sorted` to write,
  and the “In reserve” line of `socle roadmap` says how many. The closing
  of the next batch sorts them; rewriting `sorted` restarts the count.
- The closing of a milestone: `socle close JA-NNNN`, and the check,
  refuse a milestone open at the base and closed at the head as long as
  a need of the reserve lacks its reason and a `sorted` at least equal to
  the highest batch of the base. As soon as all the needs of an open
  milestone are closed, `socle state`, and `socle close` closing the last one, announce it: before closing it,
  each need of the reserve joins a milestone to come, stays in reserve,
  its reason and its sorting rewritten, or is proposed to the human for
  abandonment, by a request.

The `socle-batch` skill refers to the state for the two sortings;
`FORMAT.md` gives the fields.

To do: if the project has an open milestone, `socle state` calls to place
the needs of the reserve that have no reason; at the closing of the next
batch, put each in a milestone (its `after`) or write on its line
`reserve : <reason> · sorted : L-NNNN`, the `sorted` the state gives.
From now on, create a need with `socle new need "…" --milestone JA-NNNN`
or `--reserve "<reason>"`.

## 2026-11-27-j — The request contract says to name the key or the test a request covers

An approved request authorizes only the guardrail key or the test function
it names in its text: a request that relaxed a cap by citing only the
guardrails file covered nothing, and the human answered twice. The
contract that `socle new request` prints when a request is written now
says so, in one line, with the form of a key
(`budgets."<file>".max_bytes`).

To do: nothing.

## 2026-11-27-i — The human's word is filed by its nature: a rule as a directive, a decision as a decision, an expectation as a blocked need

The installed section of `AGENTS.md` sent every word of the human that
holds beyond the turn to the directives, which every start injects and
only their word lifts: a project decision and an expectation ended up
there too. It now says that a decision is written as a decision and an
expectation as a `blocked` need, and the `socle-request` skill details it
in a new section, "Filing the human's word by its nature"; the decision
the human gives of their own accord no longer has a rule as its example.
The guide says why.

To do: nothing; a directive already written that is a decision or an
expectation stays in force until the human lifts it.

## 2026-11-27-h — The resume wake-ups remain from one turn to the next

The `socle-resume` skill had the two resume wake-ups armed at the start
of every turn that acts and removed at its end: about one tool call in
ten of a sitting, for a safety net that only serves a usage limit. The
wake-ups now remain from one turn to the next: a turn that finds them at
the right time calls no wake-up tool, and they are removed only when a
session that hands over tidies up, or when the human says to stop. A
wake-up that fires with nothing to resume, after a turn that ended for
another reason than a limit, is checked and told in one line, without
resuming the work or re-arming. Without the `list_events` tool, the time
of the window that `rateLimitType` names is read in `get_session`, when
it gives it; a wake-up at the bound is no longer pushed back to it at
every turn. The guide says why.

To do: nothing; the installer lays down the changed skill.

## 2026-11-27-g — A command closes a backlog entry in one step: `socle close`, and its reference `this commit`

Closing a task took about eight memory steps: a journal entry written to
serve as the reference, the commit that does the work not existing yet,
the status, then `socle archive` after a refusal. `socle close <ID>` now
closes an open backlog entry of any form as “done” in one step: it sets
the status, adds to the `ref` field the value `this commit` (`ce commit`
in French), or the reference `--ref` gives, and files the entry among the
closed ones, the move in the index. It checks nothing off, and refuses
the entry that the backlog checks would refuse closed (an unchecked
criterion, a need with a task still open, what it waits on still open),
with their messages, changing nothing. `this commit` designates the
commit that wrote it on the metadata line, the one that closes the
entry: the backlog check accepts it as a reference, and `socle show`
resolves it through the file's history. The journal entry is no longer
required to serve as a reference; the `socle-batch` skill and the
installed section of `AGENTS.md` say so.

To do: nothing; a checked task is now closed with `socle close`.

## 2026-11-27-f — The state says at its top that a new session is behind the handoff waiting for it

A new session that starts on a commit older than the waiting handoff's
(the default branch when the handoff is on a work branch, a stale copy)
read its earlier instructions, skills, hooks and memory, with nothing to
say so before the guard. When the local head is a strict ancestor of the
branch that carries the handoff, `socle state` now says so at its top,
before everything else, with the instructions, skills and hooks files
(`AGENTS.md`, `CLAUDE.md`, `.claude/`) that change between the two and
the `git diff` command that shows them. The `socle-handoff` skill has the
session read what changes, once placed, before any other work.

To do: nothing.

## 2026-11-27-e — A fix that touches only the documentation and the memory is no longer judged by `tests.regression`

A commit whose subject follows the fix pattern ("Correction: …",
`[regression] fix_subject`) and that changes only documentation files
(Markdown texts outside the socle folder), with or without the memory,
was refused as a fix outside every adapter: only a validated request
admitted it. No test can prove the correction of a text:
`tests.regression` now warns, "fix that touches only the documentation
and the memory: not judged", as for a fix that touches only the memory.
A fix that also touches another file is judged as before. The
`commit-msg` hook no longer announces a refusal for these fixes, nor for
those of the memory alone.


To do: nothing.

## 2026-11-27-d — A directive created in the range is cited there without a fingerprint, and three refusals give their fix

A human's directive cited without its fingerprint was refused by
`memoire.lectures`, even in the commit that creates it, and the refusal
pointed to `socle show` without giving the fingerprint it knows. A
directive created in the judged range (absent from its base) is now
cited there without a fingerprint; a directive from before the range is
still required with its own, and its refusal gives the fingerprint of
its current version to cite. The agent's hook judges as before, and two
of its refusals say more: a shell write to a protected file says that
`rm <path>` only holds for a file git does not track; a writer it cannot
read (a python script in a heredoc) that cites a protected path says
that such a text is written with the file-writing tool.

To do: nothing.

## 2026-11-27-c — The links refusal gives the full path of a bare name, and the message that only fixes the links of a refused recap no longer has to repeat it

A name between backticks that is not a path of the repository made the
end of turn refused on “no path of that name in the repository”. The
refusal now looks for the tracked files that this name designates by the
end of their path (a bare name, or its last folders): if there is only one,
it gives its full path to write; otherwise, it says to write the name
without backticks. The message that fixes them also had to repeat the
whole recap, judged on the last message alone: when the message refused
in the same turn was refused for its links alone, and carried the recap,
the message that follows it no longer has to repeat it, and the refusal
says so. The end of turn knows it from what it already read, its trace
and Claude Code's transcript, where the refusal is recorded. The socle
section of `AGENTS.md` states the links rule in one positive sentence.

To do: nothing.

## 2026-11-27-b — The roadmap in a single form: what is being done now, the steps that follow, what is up to the human

`socle roadmap` now has a single form, made for the human to steer the
project, read on a phone: “Now”, each batch in progress, the needs it
carries and their first open tasks, or the first ready task; “Next”, the open milestones,
numbered, each as `[K/N]`, its needs closed out of their total, only the
first unfolded into its needs; “For you”, what is up to the human; “In
reserve”, the needs in no milestone, counted. It is an aligned text, each
title followed by its identifier, a request named by its title alone;
`--format markdown` puts it in a code block, for the conversation and the
CI summary, where it keeps its alignment. The compact and detailed formats, their tables and
their key are gone; the `--by` option no longer exists, and is refused
as an unknown option; `--all` unfolds every step. The needs to split and
to close stay in `socle state`, whose roadmap line no longer says
“(detailed: `--format markdown`)”. The socle section of `AGENTS.md` still
says to paste the output of `python3 .socle/socle roadmap --format markdown` when the human asks for the roadmap:
it is now the only form.

To do: remove `--by` from any call of `socle roadmap` written in the
project, outside what the installer lays down; a directive of the project
that chooses the short or the detailed format of the roadmap no longer
has an object: tell the human, who keeps it or lifts it.

## 2026-11-27-a — The skills cap goes from 8,000 to 10,000 bytes in the guardrails template

A skill is loaded whole at every use. With what justified their rules
moved to the guide (2026-11-26-l), `socle-batch`, `socle-request` and
`socle-resume` remained less than 600 bytes under their cap of 8,000: the
next rule of one of them would have had the file refused. The guardrails
template now sets `".claude/skills/*/SKILL.md" = { max_bytes = 10000 }`.
An update keeps the project's guardrails, hence its value; the skills
the installer lays down still hold under 8,000 bytes.

To do: nothing while the project's skills stay under its cap; if one gets
close, ask the human, in a request, to take up 10,000 bytes in
`.socle/guardrails.toml`, which loosens a guardrail, naming the key
`budgets.".claude/skills/*/SKILL.md".max_bytes`.

## 2026-11-26-l — What justified a rule of the skills and of the socle section of AGENTS.md without stating it moves to the guide, "Why these rules"

The socle's skills and the socle section of `AGENTS.md` are loaded whole
at every use, under their cap (8,000 bytes for a skill), and several were
touching it. What justified a rule there without stating it (the why, a
detail that orders nothing, such as what a hook refuses) leaves them, word
for word, for a new subsection of the guide, "Why these rules"
(« Pourquoi ces règles »), at the end of its "Reference"; each rule stays
in its text, intact. Touched are the socle section of `AGENTS.md` and the
`socle-batch`, `socle-resume`, `socle-request` and `socle-handoff` skills,
in both languages. The guide now also tells the human how to stop the
wake-ups of the resumption after a usage limit. The socle section of
`AGENTS.md` loses about 550 bytes; `socle-handoff` goes under 7,400 bytes,
and so do `socle-resume` and `socle-request` in English.

To do: nothing; the installer lays the changed skills and section.

## 2026-11-26-k — The directives cap goes from 16,000 to 24,000 bytes in the guardrails template

A directive is lifted only on the human's word: `memory/directives.md`
only grows, and the cap of the canonical memory, which it had taken up,
had it refused around the twenty-fifth directive. The guardrails template now
sets `"memory/directives.md" = { max_bytes = 24000 }`. Startup is not
affected: it loads the directives only by their summary line, within its
own share. An update keeps the project's guardrails, hence its value.

To do: nothing while `memory/directives.md` stays under the project's
cap; if it gets close, ask the human, in a request, to take up 24,000
bytes in `.socle/guardrails.toml`, which loosens a guardrail.

## 2026-11-26-j — A need for the human is no longer listed among the needs to split into tasks

`socle state` ("needs to split into tasks") and `socle roadmap` ("Needs
to split into tasks") listed a `for : human` need without a task, which
also shows under "For the human": they invited the agent to create a
task for a step it cannot take. Such a need is no longer split: it shows
only among what falls to the human, who carries it out; the agent closes
it on their word, and a part it can carry out is another need.
`FORMAT.md` says so at the need's form.

To do: nothing.

## 2026-11-26-i — socle new and socle show --index have the index fingerprint of the last commit cited

`socle new` wrote into a backlog entry or a decision the fingerprint of
the working tree's index, the turn's entries included; as soon as a line
of the index changed before the commit, a status moved to "in progress",
a "proposed" decision become "accepted", `memoire.lectures` refused the
entries written before that change. Forming a batch triggered it every
time. The cited fingerprint, the one `socle new` writes and the one
`socle show --index` prints at the head of the index, is now that of the
last commit, which the check always accepts; the printed lines remain
those of the working tree, where a duplicate from the turn shows, and the
header says so when the two differ. The need and the task of
`socle new need … --task …` cite the same one. The check does not
change.

To do: nothing.

## 2026-11-26-h — During an update not yet committed, the git hooks refuse only what the commit or the push brings, and the migration no longer touches the index

After an update that migrates the backlog, the commit of the request
alone was refused: the pre-commit hook judges the index with the new
engine of the working tree, which refused the old backlog, still
committed, and the old active worksite; the pre-push hook likewise.
During an update not yet committed (the engine copy changed in the
tree), both hooks also judge the tree the commit starts from, or the
push's base, with the same engine, and refuse only the findings that the
commit or the push brings; a line says how many they leave to CI. The
backlog migration and the tidying of closed entries that the update
performs now write the working tree only: the request's commit no longer
carries their renames, and `git add -A`, when the update's files are
committed, takes them. `socle archive` indexes its moves as before.

To do: nothing; the request alone of an update is committed with
`git add` on its file, `git commit` and `git push`, without stash or
`--only`.

## 2026-11-26-g — Updating a copy without release notes prints in full only those after that copy's last commit

When the replaced engine copy had no release notes, from before they
existed, the installer printed them all in full: 122 entries, about
100 KB, for a project last updated on November 13. It now reads the day
of the last commit that changed that copy: a note dated before that day
describes what the project already has, and appears by its title only,
under a line that counts them and names the file to read them in; the
others print as before. Without that day (a copy never committed, or a shallow clone that does
not hold its commit), all print as before. The proposed commit message still names them all.

To do: nothing.

## 2026-11-26-f — The end of turn no longer takes the name of a socle command, cited in "For you", for a branch to delete

On a "For you" line that says to delete a branch, the end of turn read
every name between backticks as a branch, and looked up
`prune-branches` at the origin when the line said who deletes it. The
name of a socle command is no longer read there as a branch.

To do: nothing.

## 2026-11-26-e — A fix that touches only the memory is no longer judged by `tests.regression`, and says so with a warning

A commit whose subject follows the fix pattern ("Correction: …",
`[regression] fix_subject`) and that changes only memory files was
refused as a fix outside every adapter: only a validated request
admitted it. No test can prove the correction of a memory entry:
`tests.regression` now warns, "fix that touches only the memory: not
judged", as for a fix that touches only third-party files. A fix that
also touches code is judged as before.

To do: nothing.

## 2026-11-26-d — Without `--owner`, the update keeps the owner of the CODEOWNERS in place

Rerun without `--owner`, the installer said "!! no owner (--owner):
CODEOWNERS not installed" even when the project's CODEOWNERS file already
existed. It now reads the owner on the line that protects the policy
(`/.socle/`), the one its template sets, completes the file with the
lines the template has in addition, and says so ("CODEOWNERS: <owner>
…"). The "!!" line remains only without the file, or without that line.

To do: nothing.

## 2026-11-26-c — The handoff is written before any merge: when the agent merges its pull request itself, the handoff is its last commit, and no session branch is left to delete

A session that hands over writes its handoff before any merge of its pull
request. When the agent merges it itself, the handoff is its last commit,
`--waiting` stating the merge to come: the merge carries it to the
default branch, where `python3 .socle/socle handoff check` finds it, and
the branch, which the host deletes at the merge, is not pushed again.
Before, the handoff written after the merge pushed the branch again,
which a cloud session cannot delete: it went back to the human. In a
scheduled session, the new session then starts from the default branch
(`source_revision`), and pushes to the work branch (`outcome_branch`).
When the human merges, nothing changes. The `socle-handoff` and
`socle-batch` skills and the guide say so.

To do: nothing; the installer lays the changed skills.

## 2026-11-26-b — The context threshold that makes a session hand over at the end of a batch goes from 300,000 to 150,000 tokens, on a measurement of usage

At the end of a batch, the session only chains the next one if its
conversation stays under 150,000 tokens of context, instead of 300,000;
the other conditions (the batch's cost within the five-hour window and the
week, two batches at most without a message from the human) do not change.
The measurement: running a batch of about 150 calls in a conversation of
300,000 tokens rather than in a new session, which starts from about
70,000, rereads about 35 million more tokens, some 3 points of the week;
changing sessions costs about 1. The `socle-batch` skill and the guide say
so.

To do: nothing; the installer lays the changed skill.

## 2026-11-26-a — The agent deletes its own remote branches already contained elsewhere (`socle prune-branches`); the state only gives the human their own

A remote branch whose whole content is already in the default branch, or
in the pushed working branch, is no longer the human's when its last
commit carries an agent's mark (`[agents] markers` of the policy): the
agent deletes it.

- **The command**: `python3 .socle/socle prune-branches` runs `git fetch
  origin`, without `--prune`, which would lose the commit only the
  reference of a vanished branch keeps; it checks with `git ls-remote` that each branch
  is still on the origin at the head the fetch knows, and that the branch
  keeping it contains it there, then deletes it under a lease
  (`--force-with-lease`): a branch that moved in between stays. It prints
  the command that recreates each deleted branch, and the reason for each
  branch left alone. `--dry-run` says what it would delete.
- **The state** only gives the human their own branches, and those the
  origin refused to delete (a proxy, permissions, a protection rule), with
  the reason; the refusal is kept in `.git/socle/prune-refused.json`,
  until a fetch shows the branch changed. A line for the agent names its
  own and the command.
- **The hooks**: git's pre-push hook lets a push that only deletes go
  through without running anything; the agent's hook still refuses
  `git push --delete` and `git push origin :<branch>`, and its message
  names the command.
- **The policy**: the deletion holds by default; `prune_branches = false`,
  in `[irreversible]`, turns it off, and the state then gives everything
  back to the human. The policy templates carry the line as a comment;
  rule 4 of the `AGENTS.md` template, the `socle-batch` (after the merge)
  and `socle-handoff` (after removing the handoff) skills, and the guide
  say so.

To do: nothing; the installer lays the changed skills and section, and
the agent runs `python3 .socle/socle prune-branches` when the state, the
`socle-batch` skill or the `socle-handoff` skill tells it to.

## 2026-11-25-e — The human's lasting directives have their layer, `memory/directives.md`: each with its identifier, its summary line at startup, its exact text, lifted by their word alone

A directive of the human that holds beyond the turn (a rule, a
preference, a prohibition) is no longer written in the active work: it has
its layer, `memory/directives.md`, and in the private zone its mirror, when
`[private] layers` names it.

- **One entry per directive**: `## C-NNNN — summary line` (120 bytes at
  most), then `> status : in force · source : <J-… or D-…> · date :
  <date>`, then its exact text, quoted on `>` lines, which never changes;
  the summary line may be rewritten. `socle new directive "<summary>"` lays
  the skeleton; `socle show C-NNNN` prints the exact text and its
  fingerprint.
- **Lifted by the human's word alone**: `lifted`, with
  `lifted-by : D-NNNN`, a request the human answered `approve`, in session
  as in the queue. `socle archive` moves the lifted directives to the
  journal, where their identifiers still resolve.
- **At startup**, the state gives the summary line of each directive in
  force, right after the active work, and says to read the exact text
  before relying on one. The shares of the cap become: state 25%, active
  work 18%, directives 25%, facts 20%, decisions 12%.
- **Reading is proven**: a directive cited in the memory, the journal and
  the active work included, carries the fingerprint of the version read
  (`C-NNNN@xxxxxxxx`); an added bare mention is refused.
- The guardrails template gains the directives' budget
  (`"memory/directives.md" = { max_bytes = 16000 }`), and the active work's
  drops from 3,700 to 1,600 bytes, its new share. The socle section of
  `AGENTS.md`, the guide and the `socle-request` and `socle-handoff`
  skills say so. The installer lays `memory/directives.md` empty under its
  header, on an update as on an installation, and records the memory's
  format 4 in `.socle/engine.lock`.

To do: migrate the directives of the active work into the layer, one by
one: for each, read again its exact text in the journal entry or the
request where the human gave it, lay it with `socle new directive
"<summary line>"`, write in it its `source` and that text word for word,
then remove it from the active work; a directive whose exact text is found
nowhere is asked of the human again. Declare in the guardrails the budget
`"memory/directives.md" = { max_bytes = 16000 }`, without which
`memoire.budgets` refuses the file, and lower that of `memory/active.md` to
the share the state gives, 1,600 bytes with the template's cap: both
tighten, and stay free.

## 2026-11-25-d — The organisation of the work is proportioned to what it protects: the session as the budget unit, the question of intent before the specification, the adversarial review by risk, a subagent when it pays

The `socle-batch`, `socle-review`, `socle-request` and `socle-handoff`
skills, the socle section of `AGENTS.md` and the guide change together:
each costly step (a subagent, a review, a cold reading, a request, a
handoff) is triggered by what it protects, never by the form of the
work.

- **The session is the budget unit.** At the end of a batch, the agent
  chains the next one if its estimated cost fits in what remains of the
  five-hour window and of the week, the tidying-up margin included, and
  if the conversation stays under 300,000 tokens of context, two batches
  at most without a message from the human; otherwise, it changes
  sessions. "One batch per session" goes, as does the fixed 15% threshold
  of the window when a scheduled session starts, replaced by its batch's
  estimated cost.
- **A design to settle** first asks its question of intent, in the
  conversation, in a few lines, recorded in session; its specification
  and its code are then done in the same batch, the specification first.
  What remains costly to undo goes into a request, a short one.
- **The adversarial review**, by a reviewer without context, for a batch
  that adds or changes a guardrail, a format other parts of the project
  read, or more than 150 lines of code and tests; another batch, the
  agent rereads itself on the short brief (`socle review --short`). A
  specification, documentation or memory alone get none: the human
  judges their intent.
- **A subagent implements when it pays**: independent tasks in parallel,
  or more than 400 lines changed, or long files to read; otherwise, the
  orchestrating agent implements. Its instructions name its temporary
  files with its task's identifier; a stopped subagent is resumed from
  its isolated copy.
- **The cold reading of a request**, only beyond half its budget; a
  short request, or one that only approves protected files by their
  fingerprints, leaves without it.

Also removed, for having protected nothing in use: the cap of a single
subagent beyond 75% of the week, which each subagent's measured cost
covers; the compaction asked at the end of each batch and before a long
wait, which the change of session replaces; two reminders of
`socle-request` that the socle section of `AGENTS.md` and the checks
already state.

To do: nothing; the installer lays down the changed skills and section,
and the next batch is run following them.

## 2026-11-25-c — The handoff is written in the memory, `memory/handoff.md`, and the new session resumes it on a plain request to resume, with no prompt to copy

`socle handoff write` replaces `socle handoff prompt`, with the same
options (`--waiting`, `--scheduled`, `--chain`) and the same bounds for
a scheduled session. It writes the handoff in `memory/handoff.md`, a new
layer of the format (`layer=handoff`), public, without an identifier,
whose stamp, the `written` time and the branch, identifies it whatever
commit carries it, with the chain and what is waiting. The agent commits
it last, pushes, then runs `socle handoff check` without arguments,
which must find it waiting: a handoff not committed, not pushed, or
followed by a commit the remote does not have, is refused there.

In a new session, on a first message that asks to resume or to
continue, whatever its wording, the agent runs `git fetch --prune
origin` then `socle handoff check` without arguments: the command finds
the most recent handoff on the remote branches and judges its guard,
its arguments taken from the repository. On top of the former refusals,
it refuses a handoff already resumed by another session whose removal is
not yet in the default branch. A pull request merged by squash or by
rebase, its branch deleted, no longer makes it refuse: the session
restarts from the default branch, unless another session's memory
entered it since the handoff. Without a handoff, it says so; accepted,
the session's first commit removes `memory/handoff.md`. With `--ref` and
`--head`, `check` judges the guard alone, as before. The state shows the
waiting handoff; no budget from the guardrails is required of the file.

To do: hand off following the updated `socle-handoff` and `socle-batch` skills, with `socle handoff write` instead of `socle handoff prompt`; the recap of the “prompt to copy” mode tells the human to ask for the resumption in a new session, instead of giving a prompt.

## 2026-11-25-b — An `approve` answer pushed before the change it authorizes covers it, on the branch, or merged while the task that cites it is open; the warning about the answer alone is removed

Changing the value a test expects or deleting it, changing a case file,
relaxing a guardrail key or changing a protected file requires an approval
from the human that names it. The CI of a push and the pre-push hook only
counted it when added in their range: the answer had to leave with its
change, in the same push, and `demandes.reponse-seule` warned when it left
alone. An answer given before the batch of its change, in another session,
had nowhere to wait: pushed, it went into the default branch with its
session's pull request, and no longer covered anything.

Everything is now judged from the starting point of the work: the common
ancestor of the head and the default branch, or, for the CI that follows a
merge, the base of its range. An approval added on the branch since that
point covers like one of the range: the answer pushed alone, then its
change in the next push, pass, as the CI of the pull request already
counted them. An approval already in the default branch covers on two
conditions, read at that point: an open backlog task cites it by its
identifier, and what it names is there as it was at the parent of the
commit that added its request (a test by its body, in the same file; a
case file or a protected file in full; a key by its value). The batch that
makes the change closes the task: once merged, the approval is used up,
and a second change requires a new one. A task written on the branch does
not bring it back: it is read at the starting point. The refusal names the
approvals that name the change without covering it, and why. Without a
readable default branch, or in a partial clone that lacks the request's
history, only the range counts, and the refusal says so; the CI fetches
the whole history. The fix admitted by the SHA an approval names, and the
list of private terms, still only count the range.

`demandes.reponse-seule` is removed: its warning would be wrong.

To do: an answer the human gives is recorded, committed and pushed as
soon as it is given, without waiting for the change it authorizes, and the
task that will make that change cites its request by its identifier. The
`socle-request` skill says so; its copy is protected, it is in the
installer's request.

## 2026-11-25-a — The installer says that a Kotlin multiplatform or Android module is not served by the JVM commands of the `kotlin` copy, and the adapter specification gives its own

The commands of the `kotlin` adapter assume JVM modules. In a project that
also has a multiplatform module, `./gradlew -q test` succeeded without
running that module's tests, which the socle reported green; an Android
module has no `testClasses`. At installation as at every update, while
the copy keeps commands that do not serve these modules (tests without
`allTests` or `jvmTest`, compilation through `testClasses` under
Android), the installer names the Gradle files that declare such a module, in plain text or in the version catalog, and
points to the "Kotlin" section of the adapter specification, which gives
the commands according to the project's modules. It warns without
blocking; a copy already adapted triggers nothing.

To do: nothing; the installer's warning, if it appears, says itself what to do.

## 2026-11-24-o — A `Corrige:` or `Fixes:` line written outside the last paragraph of the message makes the commit a fix, whose regression test is checked

A commit is a fix by its subject (`fix:` by default) or by a `Corrige:`
or `Fixes:` trailer. That trailer was only read in the last paragraph of
the message, as git reads trailers: a `Corrige: T-NNNN` line written in a
paragraph of its own, before the one with the attribution lines
(`Co-Authored-By: …`), did not make the commit a fix, and
`tests.regression` silently skipped checking its test, as did the
`commit-msg` hook's warning. Such a line, wherever it is after the
subject, now makes the commit a fix: the CI requires its test that fails
on the parent commit, and the `commit-msg` hook warns at commit time if it
brings none. Commits already merged are not judged again.

To do: nothing.

## 2026-11-24-n — The state no longer lists "to rewrite" a request sent back that another request cites

`socle state` listed under "SENT BACK (insufficient context) … to
rewrite" every request sent back, even when a new request had already
replaced it and received its answer; a new session, which knows only
what the state shows it, could rewrite it a second time. The request
that replaces one sent back cites it in its "Cited elements" ("Éléments
cités" in French), as the format now says; the state no longer lists a
request sent back that another request describes there. A request that
cites itself does not count.

To do: nothing.

## 2026-11-24-m — The handoff prompt no longer carries the link of the leaving session

`socle handoff prompt` no longer has a `--session` option, and its prompt
starts with “Handoff — <repository>, at <time>”: the new session did not
use the link of the leaving session (its guard only reads the branch,
the head and the time, and the commits already carry the link of their
session), and from another account it did not even open. The
`socle-handoff` skill no longer has it passed.

To do: nothing; the `socle-handoff` skill is a protected copy, in the
installer's request.

## 2026-11-24-k — The batch skill waits for the CI of the pushed commit, by its SHA

Step 3 of the `socle-batch` skill made the agent wait for `success` on
the short SHA of the head commit in the "CI" line of `socle state`. That
line follows the local head: a commit made during the wait moved it, it
said "no run" on a commit the CI had not received, and the agent was
still waiting for a CI that had long finished. The skill now has the
agent wait for the CI of the pushed commit, by its SHA (`gh run list
--commit <sha>`).

To do: nothing; the `socle-batch` skill is a protected copy, in the
installer's request.

## 2026-11-24-j — A journal entry notes no future step for the human

A journal entry that noted a step to come for the human (“the branch to
delete after the merge”) was later copied into a recap without being
checked: a branch already deleted was still given to the human to
delete. The memory format (`FORMAT.md`, “Journal” section) and the socle
section of `AGENTS.md` now say so: an entry says what happened, and what
falls to the human, the state alone computes, checked at the moment it
says it.

To do: nothing.

## 2026-11-24-i — The end of turn refuses a recap that gives a branch to delete that the origin no longer has

The agent sometimes gave the human, under "For you", a branch to delete
that the origin no longer had: taken from a journal entry, an earlier
recap or a reference the clone keeps for want of pruning, without
checking it; the state already checks them. The end-of-turn hook now
reads, in the "For you" part of the last message, outside its code
blocks, each line that speaks of deleting a branch (except a local
branch), and looks up on the origin each branch name written between
backticks (`git ls-remote --heads origin`, only if there is one). A
missing branch makes the end of turn refused, once: remove it from "For
you". An origin that does not answer refuses nothing; a warning says
so.

To do: nothing.

## 2026-11-24-h — A waiver written outside the last paragraph of the message: the refusal names the commit and says where to write it

Trailers are only read in the last paragraph of the commit message, as
git reads them. A `Waive-doc:` or `Waive-test:` line written in a
paragraph of its own, before the one with the attribution lines
(`Co-Authored-By: …`), therefore waives nothing; the refusal of
`docs.correspondance` or `tests.code-teste` used to ask for the trailer
again, without saying it had seen it. It now names the commit that
carries the line (its short SHA; at the `commit-msg` hook, the commit in
progress) and says to put it in the last paragraph, with the other
trailers, attribution lines included.

To do: nothing.

## 2026-11-24-g — The state says whether the default branch refuses force pushes and its deletion, and the guide has them refused

Outside the agent's hook, only GitHub's ruleset refuses a force push to
the default branch, or its deletion; the state only read the required CI
and the code owners' review there. The "branch" line of `socle state`
now says whether force pushes and deletion are refused, allowed or
unknown (a classic protection whose details cannot be read); allowed,
either one becomes an action for the human, with the boxes to tick in
the ruleset, "Block force pushes" and "Restrict deletions", and the link
to the page. Step 4 of the guide has them ticked along with the
required CI.

To do: nothing; the state asks the human, where needed, to have force
pushes and the deletion of the default branch refused.

## 2026-11-24-f — The state's "CI" line gives the run of the head commit, not the branch's last one

The "CI" line of `socle state` gave the branch's last run, by its name:
after the pull request was merged, the branch restarted from the default
branch still read the old head there, and a loop waiting for `success on
<short sha>` of the head commit never ended. It now looks for the runs
of the head commit itself (`gh run list --commit`), and says it has none
rather than giving another commit's. When it has several, the CI and the
distribution after a merge for instance, it gives the worst: a failure,
then what is still running, then success; `success` only reads once all
have succeeded.

To do: nothing.

## 2026-11-24-e — The state no longer reports a branch as kept by a working branch the origin no longer has

The state said of a remote branch that it was "already contained in
`origin/<work>`, the pushed working branch: its content is not lost",
even when the origin no longer had that working branch, squash-merged
then deleted, or deleted without a merge: the reference from the last
fetch kept it. Deleting the other branch would have lost its commits.
The state already asks the origin which branches it still has; it now
reports a branch as kept only if the origin still has the working branch
that keeps it. Inactive, the branch that nothing keeps any more is
reported like the others, to be examined.

To do: nothing.

## 2026-11-24-d — The batch skill: the opposing test named before the batch, and the task a review opens placed in a batch

Two rules of `socle-batch`, "Forming and announcing" and the closing of a
batch. A task that changes a behaviour names, as soon as it is written,
the test that asserts the opposite, and the request that allows changing
it is made at once, before the batch: the batch no longer stops halfway
on that conflict. The memory format (`FORMAT.md`) says so too, where it
says what a task is. At the closing of a batch, a task its review opened
joins the next batch whose rule applies, otherwise a new batch in its
need's milestone: it no longer stays outside every batch.

To do: nothing; the `socle-batch` skill is a protected copy, in the
installer's request.

## 2026-11-24-c — The next session schedules itself: the scheduled handoff, `socle handoff` and its guard

At the end of a batch, near a usage limit or before a wait of more than
an hour, the agent tidies up, then hands over to a new session in one of
two modes, which the human changes by saying so. By default, in a Claude
Code cloud session, the scheduled session: the agent creates the next
session itself and schedules its prompt, right away or at the reset of a
window already at 15% (five hours) or at 75% (week). The chain stops,
and the recap gives the prompt to copy, when the next batch has no ready
task, after two batches run without a message from the human, or if the
platform refuses to create the session. The other mode, the prompt to
copy, is the one from before: the human pastes the prompt into a session
they open; switching to it cancels what is scheduled. The new
`socle-handoff` skill gives the modes, the moment, the bounds and the
two calls; "Changing sessions" of `socle-batch` is reduced to the tidying
up, and an agent without the human to compact changes sessions without
waiting for them.

The prompt comes from a new command: `python3 .socle/socle handoff
prompt` refuses as long as the local head is not pushed, names the
remote branch, its head and the time, in UTC, then gives the new-session
prompt, with the batch and its tasks read from the state; with
`--scheduled`, it refuses at the first two bounds. In the new session,
`python3 .socle/socle handoff check`, after `git fetch`, refuses, saying
why, if someone pushed to the branch since the handoff, or if another
remote branch carries a commit dated after it that touches the memory
without being in the handed-off head: another session is working on the
project. A pull request merged by a merge commit during the wait makes
the session restart from the default branch; squash-merged, the guard
refuses. The self-test (`socle selftest`) injects a fault for each of
these refusals. A session started from a handoff prompt that its guard accepts
continues the open pull request of its branch, which becomes its own. On
waking after a limit, `socle-resume` calls the same guard, and at the
first turn it tells the human about a handoff that is waiting.

To do: tell the human, in the recap of the update, that at the end of a
batch the agent now schedules the next session itself, and that they
keep the prompt to copy by saying so; if they say so, write the
instruction in the active work, and its exact text in the journal. The
`socle-batch`, `socle-handoff` and `socle-resume` skills and the
instructions are protected copies, in the installer's request.

## 2026-11-24-b — The self-test no longer fails the CI at random on a clone of its test project

The socle's self-test plays its cases on several threads, each in a
clone of the same test project, where other cases push at the same
time. The clone was local: it read the origin's object directory, where
the quarantine of a push in progress changes under it, and failed a few
times in a hundred (“hardlink different from source”, “failed to copy
file”). And it was outside the case's guard: its failure brought down
the whole self-test, and the CI job with it, with nothing wrong in the
project. Clones now go through git's protocol (`--no-local`), which does
not read that directory, and a clone that fails only fails its case.

To do: nothing.

## 2026-11-24-a — The review sends to the backlog only what matters and was seen, or is irreversible

The sorting of a review's findings changes. Blocking findings are still
fixed in the batch. Another finding no longer goes to the backlog
because it can occur in the project's normal use: it goes there only if
it matters and has been seen in real use (a session, a CI run, a message
from the human shows it), or if its effect would be irreversible (lost
data, a push to the default branch, a deletion). Any other is dismissed,
including a case the reviewer imagines without having seen it and a
slight nuisance the agent handles itself; when in
doubt, it is dismissed, and it comes back if it is seen. The reviewer's
instructions, the `socle-review` skill, the instructions and the guide
say so: a review stops filling the backlog with edge cases.

To do: nothing; the `socle-review` skill and the instructions are
protected copies, in the installer's request.

## 2026-11-23-f — The resumption covers the wait with a bounded time and the wake-up of interrupted work

The `socle-resume` skill covers two cases its rule left. A turn that
ends waiting for an event whose latest time the agent knows (a
reminder, a background command, a CI) keeps its two wake-ups, pushed
back after that time: if a limit refuses the event's turn, the wake-up
makes it resume when the limit lifts, instead of leaving the session
stopped until the human comes back. And on the wake-up of work the
human interrupted, if the end-of-turn check refuses on failing checks,
the agent says so in one line, without finishing that work or
re-arming its wake-ups. On waking, the human's messages are read since
the agent's last work, the one that provoked the refusal included, and
the wake-up that fired, spent, is re-armed.

To do: nothing; the `socle-resume` skill is a protected copy, in the
installer's request.

## 2026-11-23-e — socle consumption counts the messages the human typed during a limit

In its section on the five-hour windows closed by a refusal, `socle
consumption` says how many messages the human typed between the
refusal and the lifting of the limit: refused, they can then be read
only in the transcript. A typed message is recognised, as in the
`socle-resume` skill, by `origin.kind`, set to `human`.

To do: nothing.

## 2026-11-23-d — The resumption tells the human the wake-ups an archived session left

The `socle-resume` skill reads the scheduled tasks at a session's first
turn, as after a compaction. The resume wake-ups of an archived session
of the same repository, which would fire for nothing, are told to the
human with their times; the agent disables them only at their request.
The skill says where the human finds these tasks themselves: the list
of scheduled tasks of their account, claude.ai/code/routines.

To do: nothing; the `socle-resume` skill is a protected copy, in the
installer's request.

## 2026-11-23-c — Without list_events, the cut read in the transcript is the first refusal after the model's last call

The `socle-resume` skill makes the reading of the local transcript more
precise when the session lacks the `list_events` tool. Several refusals
can follow one another: the cut is the first `quotaLimits` record that
follows the model's last call, and every message the human typed after
it counts, even if another refusal follows. A typed message is
recognised by `origin.kind`, set to `human`. A transcript without the
previous turn, that of a replaced container, counts as no transcript:
the conversation decides.

To do: nothing; the `socle-resume` skill is a protected copy, in the
installer's request.

## 2026-11-23-b — The startup no longer calls git hooks unwired when their absolute path designates them

The startup said “git hooks not wired” when `core.hooksPath`
designated the socle's hooks by the absolute path of `.socle/git-hooks`
at the project root, as seen after a cloud container restarted, even
though they fired. It now holds them wired. Any other path,
another worktree's included, remains a local choice: the startup still
reports it, without rewriting it.

To do: nothing.

## 2026-11-23-a — Without list_events, the resumption reads in the local transcript whether a limit cut the session off

The `socle-resume` skill gives the wake-up one more source when the
session lacks the `list_events` tool: the transcript Claude Code keeps
for the project, the most recent `.jsonl` of its folder under
`~/.claude/projects/`. The previous turn ended on a limit if a record
carrying `quotaLimits`, the refusal, closes it; its timestamp is the time
of the cut, which the recap gives instead of "an unknown time", and the
messages the human typed since are the ones that follow it. Without a
transcript, the conversation alone decides, as before.

To do: nothing; the `socle-resume` skill is a protected copy, in the
installer's request.

## 2026-11-22-j — The cold reader of a request answers in a single message, with no tool

The `socle-request` skill bounds what the cold reader of a request does:
its only message is still the brief of `socle review --request`, and it
returns its reading in a single message, launching no tool. Measured
this way, a reading reads nothing of the project outside its brief and
costs only the fixed price of a subagent, its brief and its answer,
about a third of a batch reviewer. A subagent report that counts a tool
launched means a reading that was not cold, and the recap says so.

To do: nothing; the `socle-request` skill is a protected copy, in the
installer's request.

## 2026-11-22-i — A command says what a Claude Code session cost, and what made it cost

`python3 .socle/socle consumption` reads the transcripts Claude Code
keeps for the project, or those of a folder given as an argument, and
prints in Markdown what the session cost, by day and by model, the main
conversation and the subagents apart, and what made it cost: the size of
the context read again at each call, the resumptions after a pause, the
compactions, and what the socle injects into the conversation. The cost
is weighted at the public price, an assumption that options change;
readings of the five-hour window (`--point`) say what a point of the
usage limit is worth. The report carries only aggregates, never a text
of the conversation. The guide says when to use it.

To do: nothing, except when the human asks what a session cost, or why a
usage limit fell so early: run `python3 .socle/socle consumption` and
give them its output.

## 2026-11-22-h — In a cloud session, a failed fetch of the clone's history is no longer paid again on each resume

In a cloud session, the startup hook completes a shallow clone
(`git fetch --unshallow`) in 120 seconds at most. A fetch that hung took
them again at each start of the same container, a resume or a
compaction. A failure, timed out or a non-zero code, is now marked next
to the hooks' trace: the next start of the same container retries the
history for 15 seconds only, and the `!!` line gives, as before, the
command to run again by hand before committing. The adapter's tools get
the rest of the startup delay, 270 seconds in all: at least 140 on the
first start, 245 on a resume.

To do: nothing.

## 2026-11-22-g — The guide says how to import a journal numbered like the socle's

A project that already kept a journal whose entries have the form of
the socle's (`J-`, a date and a letter) knew neither which letters its
imported entries take, nor how to cite the old ones before their
migration, which the references check says do not exist. The guide now
says so, in its reference, after the adopted project: an imported entry
keeps its identifier, except on a day the socle's journal already has,
where it takes the letters that follow the socle's own, its citations
rewritten in the same commit, except in the journal, the decisions and
the requests, where the migration's entry gives the mapping; before the
migration, a new citation names the entry by its file, its date and its
letter: on a day that clashes, its identifier would silently designate
the socle's entry.

To do: nothing, unless the project kept such a journal: propose its
migration to the human, following the guide (“A journal from before the
socle”).

## 2026-11-22-f — The guide says that a box delivering a request, a report or a memory entry is checked by what it produces

The memory format and the reviewer's instructions already said so: a
box of a task's “Done when” whose deliverable is a request posed, a
report written or a memory entry rewritten is checked by what it
produces, which the box names, not by a test. The human's guide still
said that every “Done when” is checked by a test; it now states the
exception.

To do: nothing.

## 2026-11-22-e — The installer no longer shows again in full a policy difference already shown

On every update, the installer showed in full what separates the
project's policy from the template of this version, even when the
difference was made only of lines the human wrote there on purpose,
already shown at the previous update. It now also compares the policy
with the template of the engine copy of the last commit: if each
changed line of the difference was already there, a single line says
so, with their number and the command that shows it in full; otherwise,
or without a committed copy, the difference is shown in full, as before.

To do: a difference shown in full holds at least one line that the
template of this version changes: show it to the human, who alone writes
the policy.

## 2026-11-22-d — The installer says in one line that an empty adoption has nothing to enter

An adoption that found no failing check, or an update of an adopted
project whose `[adoption] warn_only` list was empty, said nothing of the
adoption: knowing there was nothing to enter took a dry run. The
installer now says so in one line: “adoption: no check in `[adoption]
warn_only`, no finding to tolerate: nothing to enter”. A project never
adopted gets none.

To do: nothing.

## 2026-11-22-c — The settings merge keeps the project's command placed in a block of the socle

On install as on every update, the installer replaces the socle's hooks
in `.claude/settings.json` and keeps the project's. Yet it removed any
hooks block that carried a command of the socle, and with it a command
of the project placed in the same block (a `bash tools/lint.sh` next to
the socle's `Stop` hook, for instance), without saying so. It now
removes from a block only the socle's commands, keeps the block if any
are left, and names the kept command like a hook of the project in its
own block. Run again, it duplicates nothing.

To do: if a command of the project has vanished from
`.claude/settings.json` at a previous update, tell the human: only they
put it back, the file being protected.

## 2026-11-22-b — The installer names the named adapter that the copy of its language replaces

An adapter named by `--adapter`, a file or a maintained adapter, of the
language of a copy already in `.socle/adapters/` becomes that copy,
which the update refreshes or keeps: it is not set. The installer did
not say so, and its log named only the copy. It now says so with a `!!`
line, of the form of the main copy's: the adapter set aside, the copy
kept, and how to replace it. An adapter detected automatically becomes
the copy without the installer saying more.

To do: if the installer says that a named adapter is not set, tell the
human: the copy kept remains the project's, and replacing it is done as
the line says, through a request on an equipped project.

## 2026-11-22-a — On an update, the installer prints in full only the release notes that ask something

On every update, the installer printed in full each release note that
the project's engine copy did not have, even those that ask nothing:
often more than half of what it printed. It now prints in full, first,
only those whose “To do” asks something; of the others, whose “To do”
is “nothing.”, or “nothing;” followed by a detail, one line each, their
title, under a line that says how many they are and the file to read
them in. Any other form, “nothing, unless …” included, is printed in
full. The commit message it proposes still names all the entries.

To do: read the notes the installer prints in full, and do what each
one asks; a note it names only by its title asks nothing, and is read
in the file it names when it matters.

## 2026-11-21-d — The installer names the end-of-turn hook the project already has

The installer keeps the hooks the project declares itself in
`.claude/settings.json`, next to the socle's, and already pointed out a
start-up state of the project's own. It said nothing of a `Stop` hook of
the project's own: that hook fires at every end of turn next to the
socle's, and, if it runs the same checks, every end of turn pays for
them twice. On install as on update, the installer now names it, with a
line that says it may duplicate the socle's.

To do: if the installer names an end-of-turn hook of the project, tell
the human: only they remove it from `.claude/settings.json`, or leave in
it only what is the project's own, if the socle's hook already does the
rest.

## 2026-11-21-c — “What now” no longer has an update's protected files committed before its request

In a cloud session, an update that changes protected files told the
session that had to add the socle's repository to commit there, push
the branch and open the pull request, the request being put afterwards
in a new session. Yet the pre-commit hook refuses a changed protected
file that no pending request covers: that session could not do what it
was told. It now commits the protected files there only after putting
the request there, in two steps like any session, when the default
branch requires the socle CI; otherwise, it commits nothing there, and
the update is redone in a new session on the project's repository
alone, the socle's repository cloned without being added to it.

To do: nothing.

## 2026-11-21-b — An update no longer lays down a second adapter for the language of a copy already there

A project in which Python is a language besides the main one has its
copy `.socle/adapters/python.toml`. When a `conftest.py` appeared in
it, an update with `--adapter auto` detected `python-pytest` and laid
down its copy next to it: two adapters for the same language, whose
patterns overlap, which the `adaptateur.recouvrement` check then
refused. The installer compared the language of a detected or named
adapter with that of the main adapter only; it now also compares it
with that of each copy already laid down, and an adapter for that
language is that copy, which it refreshes or keeps as before.

To do: nothing, unless an earlier update laid down in
`.socle/adapters/` a second adapter for the language of a copy already
there (`adaptateur.recouvrement` failing): then propose to the human,
through a request, to remove whichever of the two the project did not
choose.

## 2026-11-21-a — Run again before an update is committed, the installer still names its release notes

The installer read the release notes already seen in the engine copy of
the working tree. Run again before the update was committed (after
`git fetch --unshallow`, or to correct `--adapter`), it found the new
copy there already and saw no new notes: the commit message it
proposes, like the step that opens the agent, no longer named them. It
now reads them in the engine copy of the last commit; in the working
tree only when the repository has no commit, or the last one has no
engine copy.

To do: nothing.

## 2026-11-20-r — The `socle-batch` skill has the agent wait, after a merge by the agent, for the workflows it starts

A merge into the default branch may start a deployment or a release; if
it failed, nothing said so, and the agent moved on to the next batch.
The merge step of the `socle-batch` skill now says it: the agent that
merges its own pull request, when the policy allows it, then waits for
the workflows the merge starts on the default branch, as it waits for
the CI, and its recap says whether they succeeded. Who merges, the step
reads in the policy, no longer in the project's instructions.

To do: nothing; the `socle-batch` skill is a protected copy, in the
installer's request.

## 2026-11-20-q — Merging its own pull request by the agent, a policy option the human enables

The hook refuses the agent the merge of a pull request, like the other
external actions. The policy the installer lays down now carries as a
comment, in its `[irreversible]` section, the `tools` line that allows
it: the engine's list of external tools, minus the merge. Only the human
enables it, by uncommenting it; the guide (“Merging by the agent”) gives
the conditions under which the agent then merges its own pull request,
and what it checks afterwards. The hook does not change: without the
line, the merge stays refused. An installed project's policy is not
rewritten; on this update, the diff of the policy shows the line.

To do: nothing, unless the human wants the agent to merge its own pull
request. They then write this line themselves in the `[irreversible]`
section of `.socle/policy.toml`, and approve it like any protected
change; the agent does not write it, it can give it to them:

```toml
tools = ['mcp__github__(delete_file|create_repository|fork_repository|create_release|push_files|create_or_update_file|enable_pr_auto_merge)']
```

A project that has already written this line has nothing to do.

## 2026-11-20-p — Deleting the remote branch no longer resets the range of a push

The pre-push hook judges the outgoing range from the remote commit; a
branch absent on the remote was judged against the default branch, where
a test that only the branch added has no earlier value. Deleting the
remote branch thus let what had been pushed to it be rewritten. When it
lets a push through, the hook now keeps the commit pushed to each remote
reference, in `.git/socle/pushed.json` (the git common directory of the
worktrees, not versioned); a vanished remote branch whose commit is not
in the default branch is judged from it, and the refusal says that
deleting the branch is not a way out. A branch merged by a merge commit,
restarted from the default branch under the same name, is judged as a new
branch; after a squash or rebase merge, the kept commit stays outside the
default branch, and the branch restarted under the same name is judged
from it: stricter, never looser; the way out is another branch name. A
clone that has pushed nothing since the update is judged as before.

To do: nothing.

## 2026-11-20-o — The review folder of a branch that merged the default branch shows only the batch

An already pushed branch that merged the default branch during a batch
gave the reviewer, along with the batch, the code and the closed entries
the merge brought. `socle review` now measures the batch's diff and
subjects from the merge redone on its start (`git merge-tree
--write-tree`, git 2.38), and a note says so; so does the diff of a
second review (`--since`), whose messages keep only the branch's
commits. A merge that cannot be
redone without conflict, or an older git, leaves the folder as before,
and the note says it also shows what the merge brought.

To do: nothing.

## 2026-11-20-n — The CI summary of a pull request links a request posed on its branch

On a pull request, the CI runs on a detached HEAD, the merge commit
GitHub prepares; a request's link pointed there to the default branch,
which does not have a request posed on the branch yet: the run summary
(`socle roadmap --format markdown`) gave it without a link. When
`GITHUB_HEAD_REF` is set, the link now points, for the repository the
CI checked out (`GITHUB_WORKSPACE`), to the head of the pull request, the second parent of the merge commit.

To do: nothing.

## 2026-11-20-m — `socle renumber` repairs a collision born of a rebase

After a rebase or a cherry-pick, two entries carried the same
identifier: `socle renumber` refused ("existed before the branch"), or
renumbered both, along with the mentions of the one already there. It
now renumbers the one the branch adds, the one missing from the base or
from the last pushed commit, and changes only the lines the branch
added: the other entry and its mentions stay as they are.

To do: nothing.

## 2026-11-20-l — `socle new` does not reuse an identifier that a tracked patch of the repository creates

A handover stores the commits not yet reviewed as patches (`git
format-patch`); an entry written before they were applied took the
number of an entry they create, and the applied patch defined it twice.
Computing an identifier (`socle new`, a request, `socle
renumber`) now skips the entry titles that a tracked patch of the
repository (`*.patch`, `*.diff`) adds to a memory file.

To do: nothing.

## 2026-11-20-k — A title that ends with a hash attached to a word keeps it

The memory reader stripped every trailing hash from a title: an entry
titled "… in a C# project" ended "… in a C" once read. Only a closing
sequence preceded by a space (`## Title ##`) is now stripped, as in
Markdown. Entry fingerprints do not change: they are computed on the raw
text; an index fingerprint changes if one of its titles ends that way.

To do: nothing; an index citation this change makes stale is refused
with the command that rereads it.

## 2026-11-20-j — A shell form the hook does not judge is no longer listed or reported: the guide keeps the hook's threat model

The `socle-review` skill, the reviewer's instructions of `socle review`
and the socle section of `AGENTS.md` no longer mention the shell form an
agent does not write: the review does not look for one, and a form found
is dismissed like any exotic finding, with no recap line naming it and
no report to the socle's repository. The guide (`python3 .socle/socle
help`) loses the list of known forms the hook does not judge and the
sentences that said when a hole in the hook opens a backlog entry; it
keeps what the hook judges, what it refuses for not being able to read
it, and what it does not model, which the protected-files check catches.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request, and the socle section of `AGENTS.md` is regenerated
with the update. A form already named in a recap is not reported.

## 2026-11-20-i — The `socle-review` skill has the human asked whether they want Fable for the reviewer of a batch implemented on Fable

A batch the human had implemented on Fable (the batch, not the
orchestrating session): the agent asks them, before the review, whether
they also want Fable for the reviewer. Outside this case, the rule does
not change: the most capable model up to Opus, never a lesser one than
the one that implemented, and Fable only if the human asks for it.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-20-h — The `socle-batch` skill places the wake-up in a cloud session, forms as a milestone what one session does not carry through, refers to the sorting of `socle-review` and gives subagents the “Economy” line

The `socle-batch` skill changes in five points:

- an announced wait has its wake-up in a cloud session (`send_later`),
  the only place where the tool exists; elsewhere, the recap's `Next:`
  line says it, and the human restarts the agent;
- a whole that one session does not carry through is formed as a
  milestone, its batches under it;
- the review's findings that do not block follow the sorting of
  `socle-review`, to the backlog or set aside, instead of all going to
  the backlog;
- the subagents' instructions carry the line “Economy: read what serves,
  not whole files; no full suite rerun without reason”;
- a subagent never receives Fable, unless the human wants it.

To do: nothing; the `socle-batch` skill is a protected copy, in the
installer's request.

## 2026-11-20-g — A test changed under its pending request is committed and pushed, the socle's CI required

A deleted test, or one whose expected value changes, or a case of a
declared case file, that a pending request names did not leave the
agent's working tree: `tests.attendus` tolerated it only at the end of
the turn. It is now tolerated like a protected file under its pending
request: if the default branch requires the socle's CI before any merge,
it is committed and pushed as soon as the request that names it is
pushed as is, and the CI refuses it until the human's answer, who reads
it in the pull request. Without that protection, nothing changes: the
commit and the CI wait for the answer. A commit without a pushed request
is still refused.

To do: nothing.

## 2026-11-20-f — A request's cold reader receives the most capable model up to Opus, at launch

The `socle-request` skill had a request read cold by a subagent of the
session's model, which the model rule of `socle-batch` may make cheaper.
Like a batch's reviewer, it now receives explicitly at launch (`model`)
the most capable model available up to Opus, whatever the session's, on
the latest version of its family; Fable only if the human asks for it.
The recap names the model: `Cold reading (<model>): …`.

To do: nothing; the `socle-request` skill is a protected copy, in the
installer's request.

## 2026-11-20-e — `socle decision --unprompted` records a decision the human gives without being asked

`socle decision` required a base answer or an option named by the
question: a decision the human gave of their own accord was recorded
under `approve`, with an invented "question asked". `socle decision "<the
decision in one sentence>" --unprompted --relayed --by <name> --quote-file
<file>` writes it with no question and no answer to choose: their exact
text under the `Decision given` section, and the `approve` answer that the
engine sets, their text quoted. It authorizes what it names as an approved
request does. The title does not cite on its own an identifier the
human's text does not cite. The `socle-request` skill and the guide say
so.

To do: nothing; the `socle-request` skill is a protected copy, in the
installer's request.

## 2026-11-20-d — The state and the end-of-turn reminder warn about an open batch that waits for more tasks than one session carries

An open batch that still waits for more open, in-progress or blocked
tasks than `[batches] max_tasks` of the guardrails, 9 by default, is
reported in the state, with what calls for action, and in the
end-of-turn reminder, under the backlog order: one line names each
batch and its count, and says to cut it into batches, or to make it a
milestone with its batches under it. A warning, never a failure. The
threshold is set like `[verify] fast_max_seconds`: lowering it is free,
raising it requires a validated request.

To do: nothing, unless the state reports a batch: cut it at its next
announcement. The key, which the installer names on update, can be
declared in `.socle/guardrails.toml` if needed.

## 2026-11-20-c — The step back is no longer required: `socle review` writes a batch's passes and the backlog check lets it close without one

`socle review` writes each pass of a batch in its “Reviews” section
without requiring the previous one's step back: no “Step back:”
paragraph, no reviewer's view on the blockers (`· same cause`, `· new
cause`), no stop on a request that cites the batch. The
`memoire.backlog` check lets a reviewed batch close `done` without a
step back. The brief of a pass beyond the first is that of any pass: it
no longer gives the reviewer the causes of the earlier passes. The
“Reviews” section keeps its passes, their commits and their `- Blocker:`
and `- Opens:` lines; a blocker line written in another form is still
refused. A step back and cause marks already written stay in the batch,
read as text. The `socle-review` and `socle-batch` skills and the guide
no longer mention the step back.

To do: nothing; the `socle-review` and `socle-batch` skills are
protected copies, in the installer's request. A batch stopped on a
request only waits for it if its `after` names it.

## 2026-11-20-b — The installer has git ignore the subagents' worktrees

The `socle-batch` skill launches its subagents in worktrees, which Claude
Code lays down under `.claude/worktrees/`; not ignored, they show in `git
status` as files to commit. The installer adds `/.claude/worktrees/` to
the project's `.gitignore`, under a comment that says so, unless a line
already ignores it, or `.claude/`.

To do: nothing; the line comes with the update, to commit with it.

## 2026-11-20-a — The agent's hook lets a protected file be restored when a request cites its folder only in a copied text

The agent's hook refused to put back as it was at the last commit a
protected file that no request approves, when a pending request, or an
approved one whose answer is not committed, cited its folder in a text
copied between backticks: an expected value of a test, an output line
(`skills du socle posés dans .claude/skills : …`). A folder that is only
one word of such a text, between backticks or in a code block, is no
longer a citation there. The file named in full, and its folder cited in
the prose or alone between its backticks (`.claude/skills/`), still
spare it.

To do: nothing.

## 2026-11-19-t — The agent's hook reads the current branch in `git push origin "$(git branch --show-current)"`

The agent's hook expands three substitutions of a `git push` into the
current branch, `$(git branch --show-current)`, `$(git rev-parse
--abbrev-ref HEAD)` and `$(git symbolic-ref --short HEAD)`, bare, quoted,
in backticks or through a variable (`B=$(git branch --show-current); git
push -u origin "$B"`), and judges the push as if the branch were written
out in full: it passes from a working branch, and it is refused from the
default branch. They were refused, like any argument it cannot expand.
When the same command changes directory, repository or branch before the
push (`cd` elsewhere, `git -C`, `git checkout`, `git switch`), or for any
other substitution (`$(echo main)`), the push stays refused.

To do: nothing.

## 2026-11-19-s — The agent's hook judges the filters of a `find` by their conjunction, and its `-path` under its starting points

The agent's hook judges the expression of a `find` that deletes or
writes what it finds by the conjunction of its filters: a protected file
is targeted only if it answers each filter of one conjunction, and the
pattern of a `-path` targets only what lies under the `find`'s starting
points. `find . -name '*.json' -path './build/*' -delete` and `find
build -path '*.toml' -delete` pass; they were refused, each filter
judged alone, and the leading star of a `-path` read from the project's
root. What a conjunction reaches stays refused (`find . -name '*.json'
-path './.claude/*' -delete`, `find . -path '*.toml' -delete`).

To do: nothing.

## 2026-11-19-r — The agent's hook judges `find … | xargs rm` as a `find` that deletes from its starting points

The agent's hook judges an `xargs` of a program that deletes what it
reads (`rm`, `mv`, `git worktree remove`…), behind a `find` that gives
it its list, as a `find` that deletes from its starting points: `find
.. -maxdepth 0 | xargs rm -rf` is refused as deleting a directory that
contains the project, and `find . -type f | xargs rm -f` as deleting the
project. They passed: `xargs` was judged only by the protected paths the
command cites. What the `find` writes on its output is guarded by its
`-print` or `-print0`, or failing those by its whole expression. A
cleanup under the project (`find . -name '*.pyc' | xargs rm -f`, `find
build -type f | xargs rm -f`) still passes. The guide no longer says
this deletion escapes the hook, and the line of `xargs git worktree
remove` in the list of known forms states its exception, behind a
`find`.

To do: nothing.

## 2026-11-19-q — The agent's hook judges the arguments that follow the script of a `python -c`

The agent's hook judges the arguments that follow the script of a
`python -c`, and those that follow the `-` of a script python reads on
its input, as the paths the script cites written out in full: `python3
-c "import sys; open(sys.argv[1], 'w')" .socle/policy.toml` is refused.
It passed: only the script was judged, and the path it reads in
`sys.argv` escaped the hook, down to Claude Code's local settings file,
which git does not track. An argument is expanded with the command's
known variables (`F=…; python3 -c "…" "$F"`); one it cannot expand
(`"$X"`, `$(…)`) is judged as the unknown path the shell would write,
refused if it can fall inside the project, free under a directory
outside it (`/tmp/$X`). A `python -c` whose arguments name no protected
file passes, as does a script that does not read its arguments (neither
`argv` nor `argparse`, `fileinput`, `optparse` or `getopt`), which does
not touch them; the list of known forms the hook does not judge enters
one that would read them otherwise (`runpy`, the `exec` of another
script).

To do: nothing.

## 2026-11-19-p — The agent's hook judges the script a heredoc gives to python

The agent's hook judges the body of a heredoc read on its input by a
`python` or `python3` launched without `-c`, without `-m` and without a
script, or with `-` as its script, as the script of a `python -c`:
`python3 - <<'EOF'` whose body writes `.socle/policy.toml`, or passes
`..` to `shutil.rmtree`, is refused. It passed: the body of a heredoc
was only text to the splitting. The body is read as written, without
expanding its variables, its leading tabs removed for `<<-`, and the
last redirection of the input wins. A script that cites no protected
file and deletes nothing of the project passes; a heredoc given to
another program (`cat > notes.txt <<'EOF'`) and a script python reads
from a file (`python3 script.py`, `python3 - < script.py`) are judged as
before. Two neighbouring forms, which no agent writes in its work, are
entered in the list of known forms the hook does not judge: the heredoc
of a substitution, and the body of a heredoc given to an interpreter
other than python.

To do: nothing.

## 2026-11-19-o — The agent's hook refuses a former number repeated in a new line, even in a file that already cites it

The agent's hook refuses the former number of a renumbered entry in a
new text; it skipped every mention the file already held before the
write. In the journal of the migration's month, which cites almost all
former numbers, a new entry that repeated one passed. It now judges the
lines the write adds or changes: a new line that repeats the former
number without the current identifier is refused, even if the file
already cites it, and an earlier line kept as is passes, even if the
write changes what surrounds it. The line that also names the current
identifier ("former → current") still passes, as does, on a metadata
line, the former number it already held: the `former` field of a
renumbered entry being closed, the source of a decision whose status
changes.

To do: if the hook refuses a former number in a new journal entry, cite
the current identifier it names.

## 2026-11-19-n — The agent's hook judges the command that a quoted substitution launches

The agent's hook judges the command that a substitution in double
quotes, `"$(…)"` or backquotes, launches as it judges that of a bare
substitution, with the functions the command defined:
`x="$(cd memory && rm -rf ../..)"`, `echo "$(rm -rf ..)"` or
`echo "$(git push --force origin main)"` are refused as without quotes.
They passed: the text of a quoted substitution was never judged. An
ordinary substitution (`x="$(git rev-parse HEAD)"`), a `"$((…))"`
computation and a commit message written by `"$(cat <<'EOF' … EOF)"`,
whose body is only text, still pass.

To do: nothing.

## 2026-11-19-m — The agent's hook judges a `git push` on its expanded arguments, and refuses an argument it cannot expand

The agent's hook read the argv of a `git push` as written: a force push
or a push to the default branch passed when its option or branch came
from a variable (`F=--force; git push $F origin x`, `B=main; git push
origin "$B"`), from a function's arguments (`f() { git push "$@"; }; f
--force origin x`) or from a substitution. It now judges the argv of a
`git` expanded with the known variables, as it judges a path, and
refuses a `git push` one of whose arguments does not expand: a variable
it does not know, a substitution (`git push origin "$(git branch
--show-current)"`), a function's arguments. A branch written out in
full, or in a variable assigned earlier in the same command, passes as
before. A global git option whose quoted value holds a variable and a
space (`git -c http.extraheader="AUTHORIZATION: bearer $TOKEN" push …`)
does not hide the push: it is judged on the argv split into words and
on the whole argv.

Two neighbouring forms, which no agent writes, join the list of known
forms the hook does not judge: the option that skips the hooks passed
through a variable, which the CI catches, and a git subcommand that
comes from a variable.

To do: if the hook refuses a push of the working branch, write its
branch out in full.

## 2026-11-19-l — The agent's hook judges the command that `uv run` and `poetry run` launch

The agent's hook removes `uv run` and `poetry run`, with their options
before `run` as after it (`uv run --with x -p 3.12 --`, `poetry -C . run
-n`), as it removes `env` or `sudo`, and judges the command they launch
as without them: `uv run rm -rf ..`, `poetry run git push --force origin
main` and a `uv run python -c` that writes a protected file are refused
as without that prefix. They passed: the hook read the program `uv` or
`poetry`. The ordinary commands they launch (`uv run pytest`, `uv run -m
pytest`, `poetry run pytest`) still pass. The guide lists two known forms
the hook does not judge: the command that `uv run --directory` or
`poetry -C` launches is read in the current directory, not in the one
they name, and the value of an option it does not know (`uv run
--python-preference managed …`) is read as the launched command.

To do: nothing.

## 2026-11-19-k — The review pass is committed, and the refusal of a reviewed batch's closing shows the history, what git gives and the three questions

The `socle-review` skill says to commit the pass that `socle review`
writes in the batch's “Reviews” section, with what the agent records in
it: written without a commit where the command ran, it was lost, and the
next pass rewrote “Pass 1” without a step back required. And when the
backlog check refuses the “done” closing of a reviewed batch, its
refusal now shows, under the reason, what the refusal of a pass shows:
the batch's history, the entries opened and closed since the start of
its first pass and the closed batches that touched the same files, then
the three questions of the step back and what to write. A check's report
prints that detail indented; the end of turn keeps only the reason.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-19-j — The same review pass is recognized on a dirty tree, and a badly written blocker line is refused

`socle review` judges the working tree, modified tracked files included,
but the pass it writes in the batch's “Reviews” section kept only its
commits: run again on an unchanged dirty tree, it took the same pass for
a new one, refused without a step back, and its line said `Commits:
X..X` when nothing was committed. The pass now keeps, at the end of that
line, the fingerprint of the tree's changes it reviewed (`Commits:
<start>..<head> + working tree <fingerprint>`), and the same pass is
given again as long as neither the head nor those changes move,
committed afterwards or not. And a line of the “Reviews” section that
presents itself as a blocker in another form than `- Blocker: <its
cause>` (`- **Blocker**: …`, `- Blocker 1: …`, `1. Blocker: …`,
`- Blockers: …`, or without a bullet, `Blocker: …`, `Blocker 2 — …`), which nothing read, is refused by the backlog check,
whatever the batch's status.

To do: if the `memoire.backlog` check refuses such a line in a batch,
rewrite it `- Blocker: <its cause>`, one line per blocker.

## 2026-11-19-i — The review brief also gives the decisions and requests cited by those the batch writes

The brief of `socle review` gave the decisions and requests the batch
writes, then those its backlog entries cite. It now also gives, once
each, those cited by the decisions the batch writes: the validated
specification that a decision of the batch applies reaches the
reviewer, who judged without it. The `socle-review` skill says so.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-19-h — A private file approved by an in-session decision is never given in the review brief, however its path is written

The review brief judged the file approved by an in-session decision
private by the path written in its `sujet` field: written
`./memory/private/…`, or through a `..` detour, a file of the private
memory passed for public and was given to the reviewer. It is now judged
by its normalized path in the repository.

To do: nothing.

## 2026-11-19-g — A box of a task that delivers a request, a report or a memory entry is checked by what it produces

The memory format said that a task's “Done when” is checked by tests,
except an action only the human can do. It now states, box by box,
another exception: a box whose deliverable is a request posed, a report
written (the account of a measurement or a trial) or a memory entry
rewritten is checked by what it produces, which the box names: the
request and the human's answer recorded in the journal, the report's
file, what `socle show` or `socle roadmap` shows of it. Any other
deliverable keeps its test. The reviewer's instruction, in the full
brief as in the short one, says to judge such a box by that product,
not by the lack of a test.

To do: nothing; a task of this form may name that product in its box.

## 2026-11-19-f — The reviewer of a review receives the brief's path, not its text

The `socle-review` skill has the output of `socle review` written to a
file outside the repository, and gives the reviewer only its path, with
the instruction to read it in full and follow it as is. Copied as the
reviewer's message, the brief stayed in the orchestrating conversation,
reread at each step: tens of thousands of bytes per pass. What the
reviewer reads does not change.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-19-e — The review brief gives the file an in-session decision cited by the batch's tasks approves

An in-session decision can designate what it approves, a file of the
repository (`socle decision --about <path>`, its `about` field). When
the entries a batch serves cite such a decision, `socle review` now
gives the reviewer the text of that file as it was at the start of the
batch, and says whether the batch changes it, after the cited decisions; the
short brief (`--short`) gives it too, after the criteria. Beyond 20,000
bytes, the brief gives only its path, which the reviewer reads in the
repository. A private file, or one outside the repository, is not
given.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-19-d — `socle review --short`, the short brief of a small batch; the review skill says when to give it

`socle review --short` gives the reviewer of a small batch a short
brief: the instruction to judge the diff and the files it touches,
without exploring beyond, the batch's diff and the criteria of the tasks
it serves, without the rest of their entries or the decisions they
cite. It refuses, saying so, a batch that touches a guardrail: the
policy or the guardrails themselves, a path the policy protects, or a
path the guardrails declare as tooling (`[tooling] paths`); `socle
review` without the option then gives the full brief. The
`socle-review` skill says when to give the short brief: a batch of under
150 lines of code and tests that touches neither a guardrail nor a
format other parts of the project read; any other batch gets the full
brief. The skill is tightened elsewhere, with no rule less, to fit its
budget.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-19-c — A failing end of turn no longer copies the test output: the name of each check, the line of each failing test and the command that shows everything

When checks failed at the end of a turn, the hook copied the whole
report, passing checks and tool output included: thousands of tokens,
reread at every later step of the conversation. It now gives only the
essentials: each check that fails or warns, with the first useful line
of each of its findings (neither empty nor decoration); for an adapter
step, its command, its code and the line of each failing test, those
where a failure word (`FAIL`, `FAILED`, `ERROR`, `échec`…) opens or
closes the line, ten at most, or failing that the last useful line of
the output; the unavailable checks, named on one line. It ends with the
command that shows everything: `python3 .socle/socle check --stage
agent` for the socle's checks, `python3 .socle/socle verify --fast` for
the adapter's steps. The block, the counter, the escalation and the
rerun on an unchanged failure do not change.

To do: nothing in the project; for the detail of a failure, run the
command the message gives.

## 2026-11-19-b — The socle-request skill: content approved in session is first written in the repository; the light variant for mechanical expected values

Content shown in the conversation that the human approves (a format, an
example, a text) is now written as is in the repository before the
decision taken in session is recorded: it designates it (`socle decision
--about <path>`), and the tasks that follow from it cite that path.
Without it, the decision kept only the question and the answer, and a
batch could build on a memory of the content.

Expected values changed mechanically, tests that read a format the human
has just approved, are validated by a question in the conversation that
names each test, with its value before and after; the answer is recorded
word for word as a decision taken in session, whose text names the
tests, and is committed with them. Any other change of an expected
value, or deletion of a test, keeps the written request.

To do: nothing; the `socle-request` skill is a protected copy, in the
installer's request.

## 2026-11-19-a — The socle-batch skill: a small task is done without a subagent, and a batch's cost is estimated on measures

A small task, under 150 lines of code and tests (a provisional
threshold, revised on the measured costs), is implemented in the
orchestrating session, unless it touches a guardrail or a format that
other parts of the project read: the fixed cost of a subagent, which
rereads instructions and code before writing, exceeded what it saves.

The fixed consumption thresholds become a rule on measured costs. A
batch's closure notes in the journal the cost of each subagent, of the
reviewer, of each request and of the tidying up. A subagent is launched
if what remains of each window covers its measured cost and that of the
tidying up; without a measure, the former thresholds hold (none beyond
85% of the week or 60% of the five-hour window). The tidying up starts
at the latest ten points from a limit. At the announcement, the batch's
cost is estimated on these measures: if it does not fit in what remains
of the window, the batch is split, starts smaller or waits for the
reset.

To do: nothing; the `socle-batch` skill is a protected copy, in the
installer's request.

## 2026-11-18-d — The state no longer gives to delete a branch the origin no longer has

The clone keeps the reference of a branch deleted on the origin until a
fetch prunes it, and the state gave it to the human to delete, or to
examine, when they had already deleted it. When it has a remote branch to
propose, the state now asks the origin which ones it still has (`git
ls-remote --heads origin`, within five seconds) and proposes only those.
When the origin does not answer, it proposes them as before, saying that
its list comes from the last fetch and that `git fetch --prune origin`
refreshes it.

To do: nothing in the project.

## 2026-11-18-c — The project's roadmap in the approved formats: the compact one in columns, the detailed one in tables, in the order of execution; the recap is no longer read in a code block

`socle roadmap` changes its rendering, not its content nor its options.
The compact format aligns in columns, counted in characters, the batches
strictly in their order of execution, each with its tasks closed out of
the total, the batch in progress marked ▶. The heading of a milestone and
its needs closed out of the total comes back each time the milestone
changes from one batch to the next; “Outside the milestones” likewise
heads, in their place, the batches that serve none. The batch in
progress and the next two, whatever their milestone, have a line each;
beyond them, each run of batches of the same milestone fits on one line,
a single batch keeps its own, and `--all` unfolds everything. It no
longer has a header line, and ends with two lines: “Outside the
batches:”, the non-zero counts and the blocked entries named, and
“Next:”, the milestones with no batch with their first open needs, then
the needs in no milestone. It still names no request. The detailed format
(`--format markdown`) keeps its title and its sentence, then gives a key
to the symbols; in the same order, under the same headings, each batch of
the window has its line (its rank in the order of execution, its title,
its state if it is in progress or stopped, the requests it waits on, its
tasks closed out of the total) and a table with one row per task: its
state and its priority as symbols (✓ done, ▶ in progress, ○ ready,
⏳ waiting, ✗ blocked, ⊘ abandoned; ↑ high, ↓ low), its identifier, its
need, its title up to its first colon, and what it waits on; each other
batch, one numbered line. Read by need (`--by need`), the needs come in
the order of their batches, each with the table of its tasks and the
batch of each. What is outside the batches keeps its sections, each as a
table. The guide shows both formats.

The end-of-turn hook no longer looks for the recap's two lines, “For
you:” and “Next:”, nor for the patterns the policy gives in their place
(`[human] recap_markers`), in a code block fenced by three backticks or
three tildes; a block never closed runs to the end of the message. An
output pasted in a block, like this compact one, which ends with its own
“Next:” line, no longer stands for a recap; the `socle-batch` skill now
says to paste the compact one in a code block into the recap of a
batch's closing.

To do: nothing in the project. The agent writes its two lines as text,
never in a code block; the hook's refusal reminds it. The CI summary and
the recap of a batch's closing take the new rendering by themselves; a
project text that quoted the old one word for word is to be reviewed.

## 2026-11-18-b — The review dossier, its skill and the questions say task, need or entry, never “topic”

The product's last texts that called a backlog entry a “topic”, and that
tests read word for word, follow the backlog's four forms. The dossier of
`socle review` gives the reviewer “the backlog entries the batch serves”,
whose criteria (a task's “Done when”, a need's “Satisfied when”) are its
bar, “the entries the batch opens”, and the decisions “they cite”; the
`socle-review` skill describes it so. The starting question on delivery
offers “one pull request per task”. The template of the framing questions
(`socle new request --questions`) speaks of the need to specify. The guide
says a hole of the hook opens “a backlog entry”.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-18-a — The duration of the steps is told, and that of the fast steps has a threshold

`verify`, `verify --fast` and `socle ci` now print the duration of each
adapter step they run, at the end of its line, then their total. A new
guardrails key, `[verify] fast_max_seconds`, bounds the total of the fast
steps: 300 seconds when the project does not write it, the value the
template sets for a new project. Beyond it, the run that runs them all
warns without failing, naming the longest step: `verify --fast` at the end
of its output; the pre-push hook on its error output, without refusing the
push; the end of turn, without blocking, in its message to the human, and
in its reason to the agent when it already blocks for another one. The
warning comes back on the line that says the steps already passed, and in
`socle state` at the start of each session, as long as the last run where
they all passed exceeds the threshold. Its trace is a local file,
`.socle/trace/duree-des-etapes-rapides`, which git already ignores. The CI
prints the durations without a threshold. The ratchet knows the key:
raising it requires an approved request that cites it; lowering it is
free. For any guardrails key, it no longer takes `nan`, which no order
compares, for a tightening: writing it in place of a value, or replacing
it, requires an approved request.

To do: nothing mandatory. The duration of the project's fast steps is not
measured on its machine: `verify --fast --redo` measures it; if it exceeds
five minutes, the state will say so at each session, until it gets shorter
or the human raises the threshold. Writing the key at 300 in
`.socle/guardrails.toml` is free and changes nothing.

## 2026-11-17-f — The project's roadmap in the state, the instructions, a batch's closure and the CI

The roadmap (`socle roadmap`) shows up where one looks for it. The state
has a line that points to the command. The socle's instructions, in
`AGENTS.md`, tell the agent to paste the detailed format
(`--format markdown`) into its reply when the human asks for the
roadmap. The `socle-batch` skill has the compact format pasted into the
recap of a batch's closure. The installed CI writes the detailed format
into the summary of each run, readable on GitHub without an agent: a
"Project roadmap" step, before the private memory, none of which goes
into it, and which does not fail the CI if it fails. The guide says so in
one sentence.

To do: nothing; the `.github/workflows/socle.yml` workflow and the
`socle-batch` skill are protected copies, in the installer's request, and
the socle's section of `AGENTS.md` is regenerated by the update.

## 2026-11-17-e — The project's roadmap at a glance: `socle roadmap`

A new command, for the human as for the agent:
`python3 .socle/socle roadmap` gives the project's roadmap, computed from
the backlog like the state, nothing written by hand. Compact (the
default), one line per milestone, with its needs closed out of the total,
and one line per batch, in their order of execution deduced from their
`after`, the batch in progress marked with the progress of its tasks;
then what is outside the batches, counted. `--format markdown` gives the
detailed format: the batch in progress and the next two task by task
(each task with its need, its priority and where it stands), the others
on one line (`--all` details them all), and, named, the tasks in no
batch, the needs to split and to close, the blocked entries, those
`for: human` and the pending requests with their link. `--by need` reads
by need, each with its tasks and the batch of each; `--by batch`, the default,
by batch. Two batches that wait
on the same batch, neither waiting on the other, are flagged: their order
is not deduced, it is chosen by an `after` from one to the other.

To do: nothing.

## 2026-11-17-d — The last engine texts that called a backlog entry a “topic”

The description of `memoire.lectures`, which `socle checks` shows, says “a
backlog entry”; the help of `socle review --since`, “the tasks of the whole
batch”; the selftest labels (`socle selftest --verbose`), “need”.

To do: nothing.

## 2026-11-17-c — The migration of the backlog into four forms no longer loses or moves content

The backlog migration, which the update runs once, fixes three cases. A
closed entry that waited for an abandoned batch or milestone started
waiting for that batch's needs still open, which `memoire.ordre` then
refused: it now only waits for what is closed. A criterion written over
several lines goes whole into the task set, instead of its first line
alone, the rest staying in the need. The title, fields and criteria of a
task set cite the current identifiers, no longer the former number of a
batch or milestone.

To do: nothing in a project whose backlog has not migrated yet. In a
project already migrated, reread the tasks set by the migration: a
mention of a former number is replaced by the current identifier that
`socle show` gives, and a cut criterion is completed from the need.

## 2026-11-17-b — The former number of a renumbered entry: the hook names the current identifier, and `socle url` resolves it

The agent hook refused the former number of a renumbered entry
(`former: B-NNNN`), written in a new text, calling it invented, while the
checks resolve it; `socle url` answered “no entry”. The hook now refuses
it by naming the entry's current identifier, which the new text cites
instead, alone or on the former number's line (the update's summary,
“former → current”); the journal that already cites it is extended
without refusal;
`socle url` gives the link of the entry that carries it, and says its
current identifier.

To do: nothing; a number taken from the journal from before the migration
is cited by the identifier the refusal names.

## 2026-11-17-a — A shell form the hook does not judge is reported to the socle's repository

The `socle-review` skill said to enter a shell form an agent does not
write, dismissed by the review of a batch, in the guide's list of known
forms. In an equipped project, the guide sits under the installed engine,
protected: the agent cannot write it. The skill now says that the recap
names the form, and that “For you” suggests the human report it to the
socle's repository (https://github.com/theodubus/socle), which keeps the
list.

To do: nothing; the `socle-review` skill is a protected copy, in the
installer's request.

## 2026-11-16-g — A batch keeps the history of its reviews, and stops on a written step back

`socle review` now writes each review pass of the batch in progress (or
of the one `--batch L-NNNN` names) in the `## Reviews` section of its
entry: its date and the reviewed commits. The agent records there the
cause of each blocker, and the entries the pass opens; a new session
reads this history as it is. From the second pass on, the brief gives
the reviewer the causes of the earlier blockers, and has it say, for
each new blocker, whether it has the same cause as one of them. Before
any pass beyond the first, `socle review` requires the step back of the
previous one: a paragraph that starts with “Step back:”, answers three
questions of nature in at least sixty words, and ends with “continue” or
“stop”. Otherwise it refuses, showing the history, the entries opened
and closed since the start of the batch, the closed batches that touched
the same files and the three questions. It refuses “continue” after two
passes in a row where the reviewer sees a same cause come back, and any
pass while the stop is not lifted: only the human's answer to a request
that the step back names and that cites the batch lifts it, never a
withdrawn request, nor an old one, even answered, that does not cite it.
The `memoire.backlog` check applies the same rules to the last pass of a
reviewed batch closed `done`: it refuses it without its step back,
without the reviewer's view on a blocker, on a “continue” after two
causes that came back, or on a stop that nothing has lifted.

To do: mark `in progress` the batch being carried out, so that its
passes are written in it; when the reviewer returns, record the blockers
there; write the step back before the next pass and before the closing;
stopping means putting a request to the human, which cites the batch and
says what goes round, the rule that makes it go round and a proposal that
bounds it.
The `socle-review` and `socle-batch` skills say so; they are protected
copies, in the installer's request.

## 2026-11-16-f — The backlog in four forms, each with its prefix: need, task, batch and milestone

A backlog entry now has one of four forms, which its prefix states: a need
(`B-`), a defect to fix or a feature to add, with its “Satisfied when”
section, a result; a task (`T-`), a deliverable that names its need
(`need : B-NNNN`), with its “Done when” section, which a test checks; a
batch (`L-`), the tasks carried out and reviewed together; a milestone
(`JA-`), the needs that serve one goal. The `form` field goes away. Each
form waits only on what is its own: a batch, on its tasks and the previous
batch; a milestone, on its needs and the previous milestone. Only a task is
ready; it takes its need's priority and waits on what its need waits on. A
need closes when its tasks are closed, at least one of them done. The
state gives the next milestone and its open needs, the next batch and its
tasks, the ready tasks, the needs to split and those to close. The commands
`socle new need`, `socle new task "…" --need B-NNNN`, `socle new batch` and
`socle new milestone` replace `socle new backlog`, which goes away;
`socle new need "…" --task "…"` sets the need and its task. A new check,
`memoire.formes`, refuses mixing the forms again.

The update migrates the backlog: each batch becomes `L-` and each milestone
`JA-`, closed ones included, keeping its former number (`former : B-NNNN`),
which `socle show` and the reference checks resolve, and without its
priority: a batch or a milestone was already never taken, it changed no
order, and `memoire.formes` now refuses it; the update names each entry it
removed it from. Every other entry stays a need, its “Done when” section
renamed “Satisfied when”; each need an open batch waits on gets a task
that takes its criteria, to which its section refers, and that the batch
waits on in its place; a milestone waits on its batches' needs. Mentions
are rewritten in the backlog and the active work; the journal, the
decisions and the requests keep the former number. A citation by the
former number (`B-NNNN@…`) is judged against the renumbered entry, like
one by its current identifier: a stale or invented fingerprint is refused
there.

To do: review what the update migrated (`python3 .socle/socle state`, the
backlog), and commit the migration with it. Then, when taking each need:
split it into tasks if it calls for several deliverables, and rewrite its
criteria as results, its tasks' as deliverables a test checks. A review
finding becomes a task if its fix is clear, a need otherwise. The
`socle-batch` and `socle-review` skills say so; they are protected copies,
in the installer's request.
The guide, the public page and the framing-questions and initialization
templates say “need” where they said “topic”.

## 2026-11-16-e — The guide no longer cites an identifier of the socle repository's memory

The guide (`python3 .socle/socle help`), under approving one's own
protected changes, cited an identifier of the memory of the repository
that makes the socle, which an equipped project does not know. It no
longer does; a test keeps the guide free of any identifier of that memory.

To do: nothing.

## 2026-11-16-d — Forming a batch sweeps the whole open backlog, and an opened topic joins its batch at once

The `socle-batch` skill now says that when forming a batch, the agent
sweeps the whole open backlog, not only the next milestone: every ready
topic to which the rule of a batch applies (the same files, the same
guardrail or the same tests) goes into it, without asking the human; that
a topic opened later joins at once the open batch whose rule applies to
it, if it is ready, in the next batch not yet in progress, never in the
batch in progress, where only the blocking findings of its review are
fixed; and that a batch that no longer fits in one session splits into two
batches, along their files. The recap states each placement; the priority
remains the human's.

To do: nothing beyond following the skill; it is a protected copy, in the
installer's request.

## 2026-11-16-c — Each requested model runs on the latest version of its family

The `socle-batch` skill now says that each requested model, for a
subagent as for the session, runs on the latest version of its family:
under Claude Code, the `opus` alias of the `Agent` tool designated an
older Opus than the session's, with nothing saying so. Each subagent's
report names the model that served it (`modelUsage` confirms it in a cloud
session, once the turn is over); the agent launches a subagent without
`model` so that it inherits the session's when the alias designates an
older version, or tells the human; the reviewer follows the same rule (the
`socle-review` skill); the batch recap states the version that served each
subagent.

To do: nothing beyond following the skill; it is a protected copy, in the
installer's request.

## 2026-11-16-b — The state says what waiting topics wait on: a topic or a request

The last line of the backlog order, in the state and in the end-of-turn
reminder, said "n topic(s) wait on an open topic" of every topic that was
not ready, including one that only waits on an unanswered request. It now
splits in two: "n topic(s) wait on an open topic" counts those waiting on a
topic, "n topic(s) wait on an unanswered request" those waiting on a
request; a topic waiting on both counts in both lines.

To do: nothing.

## 2026-11-16-a — The agent's hook bounded to the forms an agent writes: the guide gives the rule and the known forms it does not judge

The guide (`python3 .socle/socle help`) says what the agent's hook
judges: the shell forms an agent writes in its work, for every effect;
for what nothing catches afterwards (deleting the project or a directory
that contains it, an irreversible external action, a leak of the private
memory, the part of the memory that is not published), it also refuses
what it cannot read. A hole opens a topic only if its form is one an
agent writes (seen in an agent session, a skill or current
documentation); another form is entered in one line in the list of known
forms the hook does not judge, which the guide now gives: `time` before a
compound command, the patterns of a `case`, `find -exec sudo …`, a
`return` in a function, the indirect call of a function, a function
named like a command or defined by an `eval`, `eval -- f`, `git
--config-env`, what an `eval` changes other than a call, a function
called from another directory, `echo .. | xargs rm`, `xargs git worktree
remove`, what a `python3 -c` launches or builds, `coproc`. Until now, the
guide said the hook judged, whatever its form, what nothing catches.

The reviewer's brief (`python3 .socle/socle review`) and the
`socle-review` skill, a protected copy, say it too: a shell form an agent
does not write in its work, and that escapes the hook, is classed neither
as blocking, even if refused before the batch by accident, nor for the
backlog; it is dismissed, in one line, for the list. The sorting of other
findings does not change. The hook itself does not change.

To do: nothing. Deleting the project through `find … | xargs rm` still
escapes it: do not run it against the project or a directory that
contains it.

## 2026-11-15-e — The agent's hook refuses deleting the project through rsync --delete, git worktree remove and python -c

The agent's hook refuses deleting the project, or a directory that
contains it, through programs other than `rm`, `mv`, `git clean` and
`find`: the destination of an `rsync --delete` (and its variants,
`--del`, `--delete-after`…), the sources of an `rsync
--remove-source-files`, the path of a `git worktree remove` or a `git
worktree move`, also read the way git looks it up first, by the end of
the path of one of its worktrees (`git worktree remove agent-x`, run in
`.claude/worktrees/agent-x`), and the paths a `python -c` writes out in
full for `shutil.rmtree`, `shutil.move`, `os.rename` or `os.replace`. A
`find -exec` of one of them counts as a `find -exec rm`. Until now,
`rsync -a --delete empty/ ..`, `git worktree remove .` run by a subagent
in its worktree and `python3 -c "import shutil; shutil.rmtree('..')"`
passed.
The orchestrator, at the project root, still removes a subagent's
worktree (`git worktree remove -f -f .claude/worktrees/agent-x`, or
`agent-x`), a subagent another one's, and a directory of the project or
next to it stays free.

To do: nothing. To empty a directory, target a directory of the project,
or outside it a directory that does not contain it, its path written out
in full.

## 2026-11-15-d — The agent's hook judges the body of a function written without parentheses

The agent's hook reads `function name { …; }`, without parentheses, like
`name() { …; }`: each command of its body is judged, whether the body
follows the name on the same line or on the next one, and what it changes
does not carry over to what follows. Until now, the command read had
`function` for its program, and nothing in its body was judged: `function
f { git push --force origin main; }; f` and `function f { rm -rf ..; };
f` passed. Another body that bash accepts (`if`, `while`, `for`, a
subshell) is judged as if it ran where it is written: a directory it
changes becomes unknown after it, and a write into the project that
follows it is refused, as after `name() if …`. A group written at the head
of the subshell that serves as a function's body (`f() ( { cd x; }; … )`)
is no longer read as the body of that function.

Two regressions of this reading are closed in turn. On a call to a
function whose body `{ …; }` changes the directory or a variable, the
hook makes what it changes unknown and judges what follows as an unknown
state: a deletion of the project from the directory such a call leaves
behind (`function f { cd memory; }; f; rm -rf ../../<root>`) is refused,
normal use (`f() { ls; }; f; rm -rf build`) stays free. The call is
resolved when it happens, with what the functions the function calls
change, step by step, including a function defined after it or inside it
(`g() { f; }; f() { cd memory; }; g`); it counts behind `time` and `time
-p`, and in an `eval` or a substitution (`eval f`, `x=$(f; …)`), which
know the command's functions; a `bash -c`, another process, does not
know them. A quoted or escaped reserved word (`"function"`, `\function`,
`$'function'`, and a `}` that closed a body too early) is no longer read
as reserved: bash runs it as a command, and the group or body that
follows is judged as bash runs it in place.

To do: nothing. A force push or a deletion of the project written in such
a function, or let through by its call or by a quoted reserved word,
which the hook let through, is refused. A new refusal, harmless this
time: a write or a deletion through a relative path that follows a call
to a function whose body changes directory (`f() { cd memory; }; f; rm
-rf build`) is refused, as the hook no longer knows where it starts. To
run it, write its absolute path in full, or do the `cd` outside the
function (`cd memory; rm -rf build`).

## 2026-11-15-c — The review sorts out exotic findings, and its reviewer receives the most capable model

A review finding that does not block goes to the backlog if it can occur
in the project's normal use, or if nothing catches its effect afterwards;
an exotic finding whose effect is caught (by a check, the CI or an error
the agent sees at once), or an unfounded finding, is dismissed, and the
recap says why. The reviewer's instruction
(`python3 .socle/socle review`) says so, and has it return three lists,
"Blocking", "For the backlog" then "Dismissed". Under Claude Code, the reviewer receives
explicitly, at launch, the most capable model available up to Opus, never
a lesser one than the one that implemented the batch, whatever the
session's; Fable only if the human asks for it. A guardrail's threat
model is written in the topic's section or in the decision it cites. The
socle section of AGENTS.md changes (the sorting rule, a tightened text),
as do the `socle-review` skill, a protected copy, and the `HELP.md` guide.

To do: nothing, except following the sorting at the next review.

## 2026-11-15-b — The review brief measures the batch since the common ancestor, and refuses an unknown reference

`python3 .socle/socle review` measures the batch since the common
ancestor of HEAD and its base: the default branch that moved on, or a
commit pushed from elsewhere to the remote branch, no longer enter the
diff or the topics. Only the topics whose status or "Done when" the batch
changes make the reviewer's bar; a changed `after`, an added finding or a
closed topic filed away by `socle archive` are no longer there. An
unknown `--base` or `--since`, a `--since` that is not an ancestor of
HEAD, a base with no common ancestor with HEAD are refused (code 2),
instead of an empty brief. The brief says what the remote branch already
carries of the batch, over how many commits it measures a batch already
pushed, and the real reason for an empty brief (default branch guessed,
shallow clone); under `--since`, the command it proposes keeps `--since`.
After a squash merge, a branch restarted from the default branch no
longer brings the merged batch back into the review of the next one.
The `socle-review` skill, a protected copy, changes.

To do: a batch already pushed in whole or in part, or on a branch that
carries batches already reviewed, is reviewed with `python3 .socle/socle
review --base <the commit before the batch>`.

## 2026-11-15-a — The socle-batch skill says when to compact and which model for which work

The "Consumption" section of the `socle-batch` skill has two more rules.
The agent does not compact by itself: it writes the memory (active work,
journal), then asks the human to compact, at the end of a batch if the
human keeps the session beyond it, and before any wait that may exceed an
hour without changing sessions; near a limit, the threshold that changes
sessions prevails; after the pause, compacting rereads the whole
conversation at full price. The model is the one the quality of the work
calls for, never a lesser one to stay within a limit: a limit delays a
batch, it does not lighten it. Among those that do it equally well, the
one that uses the least of the limit per token, above all for the
orchestrating conversation; the human chooses the session's, on the
agent's advice; the model set by the project's instructions prevails, and
a subagent receives its own explicitly at launch.

To do: the skill is in the request for the update's protected files; once
it is in place, ask for compaction at the moments it gives, advise the
human on the session's model, and name the model of each subagent at
launch.

## 2026-11-14-k — The agent's hook sees what cp -t, find -delete, xargs, bash -ec, sort -o and python -c write

The agent's hook now judges these writes to a protected file: `cp`, `ln`,
`install` and `mv` write the directory of `-t`, `sort` the file of `-o`;
`bash -ec '…'`, `bash -lc '…'` and `bash -c -- '…'` open their command;
`find -delete`, or `find -exec rm {} +`, is judged by its starting points
and the name or path filters that guard its action, at any depth: `find .
-name '*.pyc' -delete` passes, `find . -name '*.toml' -delete` is refused.
A filter guards only the action that follows it, outside a `!` and the
other branch of a `-o`; the `*` of a `-path` crosses directories, as in
`find`. `python -c` and `xargs` of a writer, which the hook cannot read,
are judged by the protected paths they cite in full: `echo <protected
file> | xargs rm` is refused, as is a `python -c` that cites a protected
file, even to read it.

To do: read a protected file with `cat` or the file-reading tool, rather
than with a `python -c` that cites it, which the hook now refuses; it also
refuses a `python -c` that cites a directory containing a protected file,
even to list it (`os.listdir('.socle')`): list it with `ls`. The hook
likewise refuses a `find` that deletes or writes what it finds from the
root without a name or path filter, even with `-type` or `-empty` (`find .
-type d -empty -delete`, `find . -type f -exec sed -i … {} +`): give it a
name or path filter, or start it from a directory of the project.

## 2026-11-14-j — The agent's hook no longer loses the command after a hash or nested quotes

The agent's hook reads a `#` as the shell does: it opens a comment only at
the start of a word, and the comment stops at the end of its line. A `#` in
the middle of a word (`x#`, `$#`, an address) no longer loses the command
that follows, nor does an end-of-line comment lose the one on the next line.
A substitution between quotes whose argument has its own quotes (`"$(cmd
"arg")"`) is also read as the shell reads it: the command that follows it is
judged. What the substitution itself runs is still not judged.

To do: nothing.

## 2026-11-14-i — The agent's hook reads conditions and loops

The agent's hook now judges a command written behind a shell reserved word
(`then`, `else`, `elif`, `do`, `!`, `{`, `if`, `while`, `until`): a write to
a protected file, an irreversible action or a command reserved for the human
in the body of a condition or a loop no longer passes, as outside it. What a
condition or a loop changes, its directory and its variables, becomes
unknown after it, except a directory it comes back to (`for d in */; do cd
"$d"; …; cd ..; done`) without a `break` or a `continue` having left it
elsewhere; the body of a `for` is judged once per word of its list, its
variable bound to that word, so that `for d in .socle memory; do cd $d; …;
done` is judged in each of the two directories, and `for f in *.md; do sed
-i … "$f"; done` by its pattern. The body of a function (`f() { …; }`) is judged, but what it
changes does not hold for what follows: it does not run where it is
written.

To do: nothing, unless the hook now refuses a loop that writes to a variable
it does not know (`while read f; do sed -i … "$f"; done`): write the list of
files out in full, in a `for`, or handle them with the file-writing tool.
Nested `for` loops of several thousand iterations, which it does not
unfold, have the same unknown variable: split them into shorter commands.

## 2026-11-14-h — The agent's hook reads the file a command publishes from its current directory

To judge a leak of the private memory, the agent's hook reads the file a
command publishes (`git commit -F`, `gh … --body-file`, `gh api -F
field=@x`). It read a relative path from the project's root, whatever the
agent's current directory: after a `cd docs`, `git commit -F message.txt`
made it read the root's `message.txt`, not the one git publishes. It now
reads it from the agent's current directory, like the paths a command
writes.

To do: nothing.

## 2026-11-14-g — The agent's hook refuses deleting a directory that contains the project

The agent's hook let through `rm -rf ..` run from the root, and deleting a
directory that contains it (the user's directory, the one that holds a
subagent's worktrees): it would take away the code, the memory, the policy
and the hooks, and no check catches it afterwards. It now refuses deleting
such a directory through the arguments of `rm`, the sources of an `mv`,
what `git clean` sweeps and the starting points of a `find` that deletes
(`-delete`, `-exec rm`), its path expanded like any path the hook judges;
and deleting the project by a `find` that starts from its root with no
name or path filter guarding what it deletes (`find . -delete`, `find .
-type f -delete`, `find . -delete -name '*.pyc'`, whose filter comes after
the action, or `find . -path ./.git -prune -o -delete`). A directory next
to the project, a directory of the project (`find build -delete`) and a
`find` that filters what it deletes under the root stay free.

To do: nothing. Such a refusal is lifted by targeting a directory of the
project, or outside it a directory that does not contain it, written out
in full.

## 2026-11-14-f — The threat model of the agent's hook

The guide now says what the agent's hook stops: the mistakes of a
cooperative agent, before they take effect. It judges the shell forms an
agent writes in its work, and, whatever its form, what nothing catches
afterwards: deleting the project or a directory that contains it, an
irreversible external action, a leak of the private memory into what gets
published. A write to a protected file in a form one writes only to get
around it (an `eval`, `IFS`, a path built on the fly in another language)
is outside its model: the `protege.fichiers` check refuses it afterwards.
The hook itself does not change. Deleting the project still escapes it
when a program other than `rm`, `mv`, `git clean` or `find` does it
(`rsync --delete`, `git worktree remove`, a `python3 -c` that calls
`shutil.rmtree`, `xargs rm`): nothing catches it.

To do: a hole of the hook of that last kind, found by a review, opens no
backlog subject; a hole through which passes what nothing catches opens
one, whatever its form.

## 2026-11-14-e — The socle-batch skill leads a batch

A new socle skill, `socle-batch`, put in place and protected like the others
under `.claude/skills/`, says how to lead a batch from forming it to
delivering it: announcing it, one subagent per subject, the context-free
review before any push, integration, CI and merge, one session per batch,
the consumption thresholds beyond which the session wraps up, and the change
of session with the next one's prompt. After the merge, nothing is pushed
without new work. An agent without subagents leads the batch alone.

To do: the skill is in the request for the update's protected files; a
project procedure that already led its batches keeps only what is its own.

## 2026-11-14-d — A batch is kept in the backlog

A batch, the subjects led together because they touch the same files, the
same guardrail or the same tests and one review judges them, is now kept in
the backlog: a subject marked `form: batch`, whose `after` names its
subjects and the batch before it. The state shows the next batch beside the
next milestone, with what remains of it and where each of its subjects
stands. A batch is never a ready subject, and it does not close before its
subjects.

To do: record as a batch the subjects planned to be led together, instead of
writing them only in the active work; close the batch when its subjects are
closed.

## 2026-11-14-c — The release notes

This file exists. An update that copies the engine prints, between what it
put in place and the audit, the entries that the replaced copy did not have;
a copy that had none receives them all, including those that describe what
the project already has. The commit message that "What now" proposes names
their identifiers in a second paragraph, for the next session.

To do: read each entry given and do what it asks; keep that second paragraph
in the update's commit. A session that finds an update it did not run reads
the entries that this commit names.

## 2026-11-14-b — The end of turn states the update in one line

Between the installation and the push of its request, the end of turn no
longer lists each protected file that the update put in place, with its
restore command: a single line, "a socle update is waiting for its request: open it",
with their number and the command that lists them with their fingerprints
(`python3 .socle/socle check --stage agent --only protege.fichiers`). The
engine lock now names, under `[installed]`, those that the installer put in
place outside the engine, with their fingerprint: that is how the end of
turn recognises them.

To do: do not restore these files, open the request. A protected file
changed before or after the installer's run keeps its line and its restore
command.

## 2026-11-14-a — A human answer is recorded at once, and leaves with what it authorises

An answer given in the conversation is recorded in the tree right away
(`python3 .socle/socle answer D-NNNN approve --relayed …`): the state reads
the tree and no longer says it is pending. It is committed and pushed with
the change it authorises (an expected value, a guardrails key, a protected
file), in the same push, never before: the CI of a push only counts the
validations in its range. Only a protected file may precede it, pushed under
the pending request. A new check, `demandes.reponse-seule`, warns when the
answer would leave alone: in `verify --fast`, at commit and before the push.
The `socle-request` skill, a protected copy, says so.

To do: record each answer as soon as it is given, and push it with what it
authorises. Pushed alone, it does not cover the change that follows it:
record it a second time then.

## 2026-11-13-c — The review judges a batch against its topics

The file of `python3 .socle/socle review` gives the reviewer the “Done
when” of each topic the batch touches, even open, and the titles of those it
opens; the reviewer classifies each finding, blocking (a ticked criterion or
a decision contradicted, a regression, a data loss, a bypass of a guardrail
within its threat model) or for the backlog. The `socle-review` skill, a
protected copy, changes.

To do: fix the blocking findings in the batch and put the others in the
backlog; a second review only if the fix is heavy, on it alone
(`python3 .socle/socle review --since <reviewed commit>`). A topic that sets
or changes a guardrail writes, before its code, a "## Threat model" section
(what it stops, what it lets through); a topic whose design is not settled,
its specification.

## 2026-11-13-b — The agent hook expands paths as the shell does

The hook judges a path that a shell command writes as the shell would
expand it: variables, patterns (`*`, `?`), braces, `~`, `cd` and `pushd`
followed, paths relative to the current directory. What it cannot expand (an
unknown variable, `$(…)`, a `cd` to such a path) is refused if it may land in
the project. Known false refusals: `$(mktemp -d)` or
`$(git rev-parse --show-toplevel)` kept in a variable or taken as the target
of a `cd`, a `for` loop over a written list.

To do: on a refusal, write the path out in full, or assign the variable
earlier in the same command (`F=/tmp/x; echo y > "$F"`). The hook is only a
first barrier: the `protege.fichiers` check remains the guarantee.

## 2026-11-13-a — The startup output is bounded

The startup hook's output went beyond what Claude Code hands over whole, and
the agent only received a preview of it. It now fits under
`[startup] max_bytes` of the guardrails (9,500 bytes): first what calls for
action, then the state, the active work in full, the facts by their title
and the last ten decisions. A part that exceeds its share loses whole lines,
and a last “!! cut” line says what is missing and where to read it. The
active work's budget goes down to 3,700 bytes, public and private together.

To do: read at once what a “!! cut” line says is missing
(`python3 .socle/socle state --short` for the whole state,
`python3 .socle/socle show <ID>` for an entry). If the installer says the
budget of `memory/active.md` is above its share, lower it to the value it
gives (tightening is free), then shorten the active work, what comes out of
it going to the journal.

## 2026-11-12-a — Adoption only tolerates the findings already present

In an adopted project, a check under `[adoption] warn_only` no longer turns
into a warning as a whole: only the findings recorded under
`[adoption.tolerated]` of the guardrails do, and any new finding fails. On
an update, the installer records there the base's findings still present,
and says so. A renamed file keeps its findings if its key is renamed in the
same pull request.

To do: read what the installer says about the list; fix a new finding
instead of adding it, since adding loosens and awaits a validated request;
remove a finding that has gone, which is free; rename a renamed file's key in
the pull request that renames it.

## 2026-11-11-b — The agent may restore a protected file to its last commit

The agent hook lets through `git restore --source=HEAD -- <file>` and
`git checkout HEAD -- <file>`, each path written out in full, and
`rm <file>` for a file that appeared under a protected path that git does
not track. Claude Code's settings remain excluded, and a file cited by a
request whose approval is not committed is spared.

To do: nothing; this is the form that the write refusal and the
`protege.fichiers` error give, to undo a change made by mistake.

## 2026-11-11-a — The hook refuses the installer outside the lock's mode

The agent hook refuses `socle install` on an equipped project in another
mode than its lock's, and a target it cannot resolve (a variable, `$(…)`,
`~other`, in the target or in the `cd` before it). The command line refuses
abbreviated options.

To do: run the update in the lock's mode, the target written out in full
(`--target .`); changing a project's mode is up to the human.

## 2026-11-10-b — The update approved by a request

The installer returns 0 when the installation succeeded and only the
approval of the protected files is pending. In a cloud session, the request
that approves them is opened with `python3 .socle/socle new request
"<decision>"`, which prints its contract; each protected file is written on
its own line, its path and its fingerprint and nothing else, and these lines
do not count in the request's budget. The pre-commit hook refuses a
reference that the commit does not contain.

To do: follow "What now" in its order: the request alone first, pushed, then
the protected files with what cites them (journal, active work).

## 2026-11-10-a — Disposable branches

A branch whose name starts with a prefix of `[branches] disposable` in the
guardrails, `proto/` by default, is not judged by the CI on each push; its
pull request judges it whole, and the default branch's protection blocks the
merge while the CI is red. The CI workflow, a protected file, changes on the
update.

To do: nothing. A trial that should not be judged on each push goes on a
`proto/…` branch; adding a prefix loosens, and awaits a validated request.

## 2026-11-09-a — The reading fingerprint no longer covers the metadata

The fingerprint of a memory entry (`ID@xxxxxxxx`, which
`python3 .socle/socle show` prints) covers its title and body, without the
`>` lines that follow the title: changing a status no longer outdates a
citation. All fingerprints therefore change with this version; a citation
written before remains accepted as long as it matches. A citation no longer
proves that a status was read.

To do: read an entry again (`python3 .socle/socle show <ID>`) before citing
it anew, to take its fingerprint; do not rewrite the old citations. Read the
status in the index (`python3 .socle/socle show --index decisions`, or
`backlog`).
