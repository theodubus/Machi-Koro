# The socle: how it works

How the socle carries a project over time, and how far to trust it: for each
protection, what it stops and what it lets through. Everyday use is in
[the guide](HELP.en.md), the detail of the rules in
[the reference](REFERENCE.en.md).

“You” means the human of the project.

## The principle

A code agent works fast, starts from scratch at every session, and is wrong
with confidence. Asking it to be more careful is not enough: the instruction
is lost with the conversation. The socle rests on three rules.

1. **What matters is in the repository.** Decisions, facts, directives and
   work to do are files versioned with the code, which every session reads
   again.
2. **What can be verified is verified by a program.** The engine of the socle
   is a Python script, without artificial intelligence: for the same mistake,
   it always gives the same refusal.
3. **What cannot be verified comes to you**, in a form that can be settled in
   a few minutes.

So the agent writes everything, the code, the tests, the documentation and
the memory; the engine checks; you decide.

## The life of a session

```mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    actor H as You
    participant A as The agent
    participant S as The socle
    participant G as GitHub
    S-->>A: the project's state, the active work, your directives
    H->>A: “add the PDF export”
    Note over A: writes the code, the tests,<br/>the docs and the memory
    A->>S: runs a command
    S-->>A: refused if it is irreversible
    A->>S: ends its turn
    S-->>A: refused: “no test names export()”
    Note over A: writes the test
    A->>S: commits, then pushes
    S-->>A: checks and tests: green
    A->>G: opens the pull request
    G-->>A: the CI runs everything again: green
    A->>H: the recap, which ends with “For you” and “Next”
```

**At the start**, the agent does not receive the whole memory, but the
essentials: the project's state, computed at that moment from git, GitHub and
the memory (the commit, the CI, what is ready, what is waiting for you), the
active work, your directives, the titles of the facts and the latest
decisions. All of it fits in less than ten thousand characters; the rest is
read on demand, by its identifier.

**During the turn**, a hook examines each command and each write before it
takes effect. **At the end of the turn**, the checks run again: as long as
they fail, the agent is sent back to work; at the third attempt, or if nothing
changed since the previous one, the turn ends and you receive the report; the
commit and the CI still refuse that work. **At commit and at push**, the git
hooks judge what is being sent. **On GitHub**, the CI runs everything again.

**The recap** closes each intervention. “For you:” says what is up to you, and
“nothing” when there is nothing; “Next:”, what the agent will do and what it
is waiting for.

## From one session to the next

A conversation that grows longer costs more and more, and ends up being
summarised. The socle prefers short sessions, which hand over to one another.

```mermaid
flowchart LR
    A["<b>Session 1</b><br/>runs one batch or two,<br/>tidies the memory"] -->|"writes its handoff,<br/>pushes it"| P[("the repository")]
    P --> G{"the guard:<br/>has anyone else<br/>worked<br/>since?"}
    G -->|no| B["<b>Session 2</b><br/>resumes at the next batch"]
    G -->|yes| C["stops,<br/>and says why"]
```

**The handoff** is a small file of the memory: the branch, the batch that
follows, what is waiting. The new session finds it, and its guard makes sure
the work is not done twice: it refuses if someone pushed to the branch, if
another session wrote the memory, or if the handoff has already been resumed.

**Two modes.** In a Claude Code cloud session, the agent creates the next
session itself and schedules its start, at the time your usage limits allow;
after two batches without a message from you, or when nothing moves without
you, the chain stops. In the other mode, you open a new session whenever you
want, on whichever account you want, and write “resume” there.

**A usage limit** cuts a session off in the middle of its work. In a cloud
session, the agent has scheduled its own wake-up, five minutes after the limit
lifts: it makes sure it really was cut off, then picks up where it was.

*What this lets through.* The chaining, the wake-ups and the session names
exist only in a Claude Code cloud session. The guard sees only what is pushed:
two sessions opened at the same moment, neither of which has pushed anything
yet, do not see each other.

## Why trust the memory

A memory written by an agent has two possible defects: it is false, or it is
out of date. Each layer has a rule against both.

| Layer | What it keeps | Its rule |
| --- | --- | --- |
| Facts | what is established | a status (measured, assumed, refuted, validated) and a proof; changes only with a new proof |
| Directives | your working rules | your exact text; only your word lifts them |
| Decisions | a choice and its reasons, one file each | are not rewritten; another one supersedes them |
| Requests | what was asked of you, and your answer | frozen once answered |
| Journal | what happened, dated | append only |
| Backlog | the work: needs, tasks, batches, milestones | closes on checked boxes and a reference |
| Active work | where the work stands | rewritten, and short |

| What guarantees it | What it lets through |
| --- | --- |
| **The references are true.** Every file, commit, link or identifier cited exists: the hook refuses the invention when it is written, the CI afterwards. | Existence is verified, not meaning: a real proof that does not show what the fact states passes. |
| **A fact says where it comes from.** “Measured” requires a proof, “refuted” is struck through and stays, “validated” cites your answer; what is not verified is written “assumed”. | An agent that notes “measured” lightly, with a reference that exists. |
| **The agent read again before deciding.** A new decision cites what it read with a fingerprint, computed on the text: stale or invented, it is refused. | The fingerprint proves that the right text was displayed, not that it was understood. |
| **Nothing is erased silently.** Journal and decisions are append-only, a fact does not disappear, and git keeps the rest. | A false entry stays, and another, more recent one corrects it. |
| **Your words are kept word for word**, never summarised. An answer counts only for a request already pushed, which you were therefore able to read. | The agent copies them itself: the engine does not compare them with the conversation. They are read over in the pull request. |
| **The memory follows the code.** A turn that changes code without touching the memory is sent back to work. | The check sees that it changed, not that it says everything: an instruction given in passing and never written down is lost. |
| **The documentation follows too**, for each document the project has linked to the code it describes: changing that code without the document is refused. | A document nobody linked; a waiver with its reason in the commit, which the CI displays. And the check sees that the document changed, not that it tells the truth. |
| **It stays readable.** Each file has a size cap (the journal, once full, continues in another one), and what the startup cuts is announced. | What is cut is read only if the agent goes and gets it. |

In case of disagreement, the order is fixed: the code and the tests first,
then the facts, then the journal.

## Why trust the tests

When the same agent writes the code and the tests, a green test does not prove
much: changing the test is easier than fixing the code. So the socle watches
the tests themselves.

| The fault | What stops it | What still gets through |
| --- | --- | --- |
| A test that asserts nothing: without an assertion, `assert True`, or disabled without a reason | It is refused, at the end of the turn, at commit and in CI. | A real assertion, but too weak: only the mutation sweep sees it. |
| An expected result changed so that the test passes, or a test deleted | Refused until you have approved a request that names the test. | A value changed outside an assertion, in a constant or a helper function, is reported by the check, even in the CI, without being refused. |
| Code added without a test | A public function that no test names is refused. | Naming it is not testing it. The agent can also waive it, with a reason the CI displays. |
| A fix that fixes nothing | The test of the fix is run again on the code from before: it must fail there. | Only a commit announced as a fix (“fix:” in the title, or `Fixes:` at the bottom of the message) is judged. |
| Green tests on code they do not verify | The mutation sweep, every week. | What happens between two sweeps. |

**The mutation sweep** damages the code on purpose, one line at a time (a `+`
becomes a `-`, a condition is reversed), and runs the tests again. A change
that no test notices is a “survivor”: a line whose behaviour nothing verifies.
Each module has its cap of survivors, which does not go up without your
approval; beyond it, the sweep opens an issue. It exists for all the
maintained languages, except a Python project without pytest.

The test suite itself runs at three moments: at the end of each turn that
changed code, before each push that changes anything other than the memory,
and in CI.

## Why trust the guardrails

A guardrail is anything that holds the agent back: the checks, the hooks that
run them, the CI. One that can be forgotten, bypassed or loosened guards
nothing; so three levels cover for one another.

```mermaid
flowchart LR
    A(["The agent<br/>works"]) --> E1
    E1["<b>1. During the turn</b><br/>the agent's hooks<br/><br/>before the action,<br/>then at the end of the turn"] --> E2
    E2["<b>2. At commit, at push</b><br/>git hooks<br/><br/>what is being sent"] --> E3
    E3["<b>3. On GitHub</b><br/>the CI<br/><br/>everything, against the<br/>default branch"] --> F(["Merge"])
```

| Level | What it stops | What it lets through |
| --- | --- | --- |
| **The agent's hooks** | Before it takes effect, an irreversible action: a push that is forced or to the default branch, a publication, the deletion of the project, a protected file. | They exist only for Claude Code. They stop the mistakes of a cooperative agent, not an agent that would look for a roundabout form. |
| **The git hooks** | A commit whose checks fail, a push whose checks or tests fail, whatever the agent. | `git commit --no-verify` skips them. The hook refuses it to the agent; nothing forbids it to you. |
| **The CI** | Before the merge, any check the other two missed: it runs them again. | An action already gone. Against a force push to the default branch, only GitHub remains: “Block force pushes”. And the CI blocks the merge only if GitHub requires it: two settings to make at the installation, which the state asks for if they are missing, and which GitHub does not offer to a private repository of a free account. |

**A Claude Code commit carries the trace of its hooks.** If a session worked
without them, the CI sees it and refuses.

**The ratchet.** A threshold (an allowed size, a number of survivors, a pace)
is tightened freely and is loosened only with your approval. So the agent
cannot make a check pass by loosening its threshold.

**The protected files.** The policy, the hooks, the socle's CI, its engine,
its skills and the adapter (the file that says how to build and test the
project's language) change only with an approval that bears on their exact
content: one more character after your approval, and it no longer counts.

**The self-test.** A check nobody has ever seen fail proves nothing. At each
change of the engine, the socle installs a test project, commits more than 250
known faults in it, one by one, through the same hooks and the same CI as
yours, and verifies that each one is stopped by the intended check. More than
150 healthy cases must, for their part, pass.

*What this lets through.* The self-test proves that the known faults are
stopped, not every fault. The ratchet holds only the thresholds that are
written. The trace of the hooks is a line of the commit message: it spots a
session without hooks, not a line written on purpose. And a human who
administers the repository can lift each of these protections.

## How the work moves forward

**A need** states the problem and what satisfies it; **a task**, a deliverable
and what makes it done; **a batch**, the tasks that touch the same files,
carried out and reviewed together; **a milestone**, the needs of one goal. The
order is computed: nobody writes the roadmap, it is deduced from the backlog
at each reading.

**A batch** is announced, carried out, reviewed, then delivered on a pull
request. When it touches a guardrail, a format other parts read, or more than
150 lines of code and tests, another agent reviews it, without having seen the
conversation: it tries to find fault with the batch against what its tasks
promised. Blocking defects are fixed before the delivery.

**The direction review**, every five batches, asks the other question: does
the effort go towards the project's goal? A new reviewer returns at most three
suggestions, each with its evidence; you keep them or set them aside.

**Skills** are the rare procedures, which the agent loads only when it needs
them. The socle has its own; a procedure of the project, gone through a second
time, becomes one.

*What this lets through.* A reviewer is an agent, which misses defects too.
And whether a review took place is not checked: the agent answers for it, its
recap says so, and the batch's entry keeps the trace of it.

## What is up to you

The policy, a file that only you change, says what the agent has the right to
do alone and what is up to you. The agent decides alone on what is easily
undone and can be measured. It asks you about what is costly to undo,
irreversible, or would weaken a guardrail.

**A request** reads without recalling anything of the project: the context,
the options, the risk of each, a recommendation, what is verified and what is
assumed. A check refuses one that cites an entry number without saying what it
is, and a long request is first read over by an agent that has only its text.
Without an answer, nothing it asks for is done: the agent carries out what
does not depend on it, then stops and tells you.

*What this lets through.* A well-formed request can ask the wrong question, or
a recommendation can be mistaken. It is your judgment that stops it, and
nothing else.

## The code of a private project

**The names not to publish** (a client, a code name) are kept in a list: a
file that contains one, common variants included, is refused. The memory, for
its part, may cite them.

**The public copy** runs the tests of a private project in a public
repository, where CI minutes are not counted. Only what you have named leaves
for it, without history or memory, and everything that leaves is searched for
a secret or a name of the list.

*What this lets through.* A name the list does not know, a secret of an
unknown form, the content of an image. What has been published cannot be taken
back.

## What no check says

That the need is the right one; that the interface is pleasant; that the
architecture will hold. The socle guarantees that what is stated can be
verified and that what has been decided is not lost. The rest takes reading,
trying and deciding.
