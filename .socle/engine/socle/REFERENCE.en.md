# The socle: reference

The detail of each rule, each setting and each rare case, filed by theme.
This document is for looking things up; it is not read from end to end.
Everyday use is in [the guide](HELP.en.md), the principles and their limits in
[how it works](HOW-IT-WORKS.en.md).

“You” means the human of the project. A command is written
`python3 .socle/socle <command>`, at the project root; `--help` lists them
all, and `<command> --help` gives the options of each.

1. [Installing and initialising](#1-installing-and-initialising)
2. [The memory](#2-the-memory)
3. [The human's decisions](#3-the-humans-decisions)
4. [The agent's work](#4-the-agents-work)
5. [The sessions](#5-the-sessions)
6. [The checks and the hooks](#6-the-checks-and-the-hooks)
7. [The CI, the durations and the thresholds](#7-the-ci-the-durations-and-the-thresholds)
8. [Upkeep of the socle](#8-upkeep-of-the-socle)
9. [A private project](#9-a-private-project)
10. [Why these rules](#10-why-these-rules)

## 1. Installing and initialising

### The installation command

```sh
git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
cd <project>
PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<owner> --language en
```

| Option | Effect |
| --- | --- |
| `--owner @<owner>` | the owner of the protected files, entered in `.github/CODEOWNERS` |
| `--human <name>` | the human's name, which signs the answers the agent relays; by default their git name, except in a cloud session, where the git identity is the agent's |
| `--adoption` | equips an existing project (below, “An adopted project”) |
| `--adapter <name or file.toml>` | imposes the language instead of deducing it: a maintained adapter, or the file of an adapter of the project's own, judged by the adapters' contract before it is laid; repeated, one per language, the first being the main one |
| `--mutation-caps <file>` | takes over mutation caps already measured (a `[mutation.caps]` table in TOML) instead of setting these modules “to measure” |
| `--language en` | memory and messages in English; without it, in French |
| `--public-copy`, `--public-copy-paths` | runs the CI in a public copy of the code (section 9) |

The installer ends with the next steps, each with its command. It returns 0
when the installation succeeded, even if an action of the human is awaited
(approving their protected files), 1 when another check fails, and 2 when it
refuses to install. Its audit runs the checks, not the adapter's build or
tests: `python3 .socle/socle verify --fast` runs them, before the first
commit.

### In a cloud session

The agent installs the socle from its public repository, which is cloned
without being added to the session. The agent's hooks load in the session that
installs, from the tool call that follows the writing of its settings: from
then on, a protected file (the adapter, the CI, the policy) can no longer be
fixed by hand. What is wrong is fixed by running the installer again with the
right options. A trial is undone by committing it on its branch, then going
back to the starting branch with `git switch`, never file by file, which the
hook refuses: uncommitted, its files would follow, and the installer run again
would see an update.

Once the pull request of the installation is merged, the work continues in a
new session, which starts from the default branch and receives the state as
soon as it starts. A session that adds a second repository is not picked up
again: with two repositories, it restarts outside the project root, without
the agent's hooks.

The container starts from scratch at every session. The start-up hook installs
the adapter's tools in it, with the commands the CI runs for them, and
completes the history of a shallow clone, which would lack the commits the
memory cites; only the session that installs the socle installs them itself.

### The project's languages

**Several languages.** A project written in several languages has one adapter
per language: the installer sets one per language it recognises, or those it
is given (`--adapter python-pytest --adapter kotlin`), and each file is judged
by the one of its language (the [adapters
specification](adapters/README.md), in French).

**A language in a subfolder.** A language whose manifest is only in a
subfolder gets no adapter automatically, since its commands run at the root.
Automatically as with `--adapter`, while no adapter covers it and its manifest
is not under a declared third-party path, the installer says so, with its two
ways out: an adapter of the project's own whose commands enter the subfolder,
or the subfolder declared third-party.

**A language to come.** An adapter can be set before the first file of its
language: the CI prepares its tools only once its build file is there (the
Gradle cache waits for a Gradle file), and its capabilities wait for the first
source file, which `verify` reports as a warning.

### The hooks the project already had

The installer points out a `SessionStart` hook of the project's own: remove it
from `.claude/settings.json`, otherwise each session receives two states. It
names likewise a `Stop` hook of the project, which fires at every end of turn
next to the socle's and may duplicate it. A command of the project placed in
the same block as a hook of the socle is kept and named: the installer removes
from the block only the socle's.

### Protecting the default branch

Without the CI “Socle — verify, checks, self-test” required before any merge,
a red CI does not prevent merging. Outside the agent's hook, only GitHub
refuses a force push to the default branch, or its deletion; the state says
whether they are refused, and otherwise asks you to have them refused. The
code owners' review is added only if another human reviews: the author of a
pull request cannot approve it, and the agent opens its own under your name.
GitHub offers these rules to a private repository only from a paid account
([its
documentation](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)):
without them, the agent's hook still refuses the force push, and a red CI
shows only in the pull request.

### An adopted project, an imported journal, a subfolder of other agents

**An adopted project** (installed with `--adoption`). The checks that failed
on the existing code are named in `[adoption] warn_only`, and the findings
present at installation in `[adoption.tolerated]`, per check, under a key that
depends neither on the line number nor on the language: the file and what the
finding cites (`"README.md — missing.md"` for a dead link). Those stay
warnings; any new finding of these checks fails. The state says, per check,
how many findings adoption still tolerates; at zero, the check can leave
`warn_only`.

- A finding the CI no longer sees is reported: removing it from the list is
  free, adding one requires an approved request that cites it.
- Renaming a file that carries some is settled in the same pull request: the
  check fails and says to rename the key, which the ratchet allows. Only a
  rename that git recognises is followed: commit the rename alone, before
  editing the file; failing that, fix the finding, or tolerate it through an
  approved request.
- A project adopted before this rule gets its list on the update, made of the
  default branch's findings (those born on the branch are not tolerated, the
  installer names them); while it is missing, the state says the check is
  entirely disarmed.
- When the adoption finds no failing check, or `warn_only` is empty on update,
  the installer says so in one line: nothing to enter.

**A journal from before the socle.** A project that already kept a journal
whose entries have the form of the socle's (`J-`, a date and a letter)
migrates it into `memory/journal/`, each entry in the file of its month, in
the socle's format; from the installation on, a new entry is written in the
socle's journal only. An imported entry keeps its identifier, except on a day
for which the socle's journal already has its own (the day of the
installation, which opens it): the imported entries of that day take, in their
order, the letters that follow the last one of the socle's journal, and their
citations are rewritten in the same commit, except in the journal, the
decisions and the requests, which are not rewritten: the journal entry that
records the migration gives there the mapping of that day's letters. The old
journal is removed in that commit, or keeps only a pointer to
`memory/journal/`: otherwise its headings for a renumbered day would designate
other entries. Until the migration, the references check refuses the
identifier of an old entry, except on a day that clashes, where it silently
designates the socle's entry with the same letter: the citations the project
already has are tolerated at adoption, and those the migration resolves are
then removed from the list; a new citation, whatever its day, names it without
the form of an identifier, by its file, its date and its letter (“entry B of 3
March 2026 in the old journal”).

**A subfolder worked on by other agents.** When other agent sessions, which
have neither the socle's hooks nor its rules, work on a subfolder on their own
branches (a user interface, for instance), declare it third-party in the
guardrails (`[thirdparty] paths = ["ui/**"]`), then approve it, since it is a
loosening (`python3 .socle/socle approve --keys thirdparty.paths --text
"<reason>"`). A commit that touches only third-party paths is then not a
commit of the project: it is exempt from the hooks' trace, a test waiver it
carries is neither judged nor read (it waives no function of the project), a
fix there is only warned about, and its pull request passes the socle's CI.
Nothing needs setting on GitHub, or in the pre-push hook, which those sessions
do not have: the socle's CI, required before merging or not, judges them this
way. Two limits:

- a commit that also touches a file of the project (the memory, the
  documentation, a file at the root) is judged as a whole, and refused without
  the hooks' trace: those sessions stay in their subfolder;
- the adapter's capabilities (build, tests) run as it declares them: if they
  cover the subfolder, it must build and its tests pass, or you exclude it
  from the adapter's sources, a protected file.

## 2. The memory

The format of each layer, field by field, is in [its
specification](FORMAT.md), in French. This section says how it is used.

### What the agent receives at startup

The project's state, the active work, the directives in force by their summary
line, the titles of the facts and the last ten decisions. This startup stays
under `[startup] max_bytes` of the guardrails, a cap set below what Claude
Code hands over whole to the agent, of which each part has its share: a part
beyond its own loses whole lines (the state first what can be read elsewhere,
never what calls for action before it; the others from their end), and the
last line says which, by how much, and how to read the rest. The active work's
budget fits in its share: at its allowed size, it is never cut. The rest of
the memory is read on demand, with `socle show <ID>`.

### The directives

**A lasting directive.** A rule, a preference or a prohibition that holds
beyond the turn, the agent writes at once into the directives
(`memory/directives.md`, with `socle new directive`): a summary line, which
every session receives at startup, your exact text, which never changes, and
its source in the journal. Before relying on a directive, it reads its exact
text again (`socle show C-NNNN`), and any citation of a directive in the
memory proves it by its fingerprint. To lift one, say so: the agent records
your word in session, then marks the directive “lifted”, with the decision
that lifts it (`lifted-by`); only your word lifts it, and `socle archive` then
moves it to the journal. A directive you change becomes a new one, and your
word lifts the old one.

**What is not a directive.** A decision about the project is written as a
decision, an expectation as a `blocked` need: filed as a directive, it would
weigh on every start, and would only be lifted by one more word. Likewise what
you say “for this session”: the agent holds to it until the session ends, in
the active work, then removes it; only the journal keeps it.

### The backlog

Four forms of entry, each with its prefix, one per file:

| Form | What it is | What makes it done |
| --- | --- | --- |
| **need** (`B-`) | a defect to fix or a feature to add | “Satisfied when”, a result |
| **task** (`T-`) | a deliverable that serves a need | “Done when”, what can be verified |
| **batch** (`L-`) | the tasks that touch the same files, carried out and reviewed together | its tasks closed |
| **milestone** (`JA-`) | the needs that serve one goal | its needs closed |

A task is judged on its boxes (“Done when”, which a test checks; a box that
delivers a request posed, a report written or a memory entry rewritten is
checked by what it produces, which the box names: the request and your answer,
the report's file, what `socle show` shows of it). Each entry says what it
waits on (`after`: another entry, or a request until it is answered). Its
boxes all checked, the agent closes it in one step, `socle close`, which sets
its status, its reference (by default, the commit that closes it) and its
filing.

**Placing a need.** A need is born in a milestone (`socle new need "…"
--milestone JA-NNNN`) or in the reserve, outside the milestones, with its
reason (`--reserve "<reason>"`). At the closing of a batch, the agent sorts
those the state calls to place, without a reason or unsorted for fifteen
closed batches, and sorts the whole reserve again before closing a milestone:
each need joins a milestone to come, stays with its reason, or is proposed for
abandonment in a request.

**Priority.** A need or a task can carry `priority: high` or `priority: low`;
the normal one is not written, and a task takes its need's. Telling the agent
is enough, and it does not change a priority you gave. The ready tasks are
sorted by priority, and the low-priority ones stay apart: the agent takes them
only when convenient, and says so when announcing the batch. A milestone
carries a rank, `rank: 1`, that you set: between two milestones that no
`after` orders, the smaller goes first, without blocking the other. Two
milestones ranked by their number alone, the roadmap says so, and the agent
asks you for their order.

### The roadmap

`socle roadmap` has a single form, in four parts.

- **Now**: each batch in progress, marked ▶, then each need it carries, with
  its first open tasks; with no batch in progress, the first ready task, under
  its need, with the number of the others.
- **Next**: the open milestones, in their order of execution, each with its
  needs closed out of their total. Only the first is unfolded into its needs:
  the closed ones counted on one ✓ line, then ▶ served by a batch in progress,
  · other (`--all` unfolds them all).
- **For you**: the actions to take and the pending requests; a “For you,
  later” line tells the actions you cannot take yet, and what they come after.
- **In reserve**: the needs in no milestone, counted, and how many are to
  place.

A “Warning:” line tells of a blocked entry, or of two batches whose order is
not deduced. A title reads up to its first colon. In the terminal, each title
is followed by its identifier, and a line wraps under its own column, at the
width of a phone; no request is named by its own. With `--format markdown`,
each entry stays on its line, unwrapped, a milestone's needs under the bracket
of its count, in a code block marked `diff`, which a phone scrolls, where it
rewraps a block marked `text` at its width: this is how the conversation and
the summary of each CI run give it.

The agent gives it as is: the end of turn refuses a message that copies its
steps in another form, without its title line (a `[1/4]` count next to an
identifier, or three steps named on numbered lines; named in prose, to discuss
their order, they pass), and, after a batch is closed by `socle close`, once,
one that does not give it.

### Specifications and test cases

The project declares where its specifications live (`[specs] paths` in the
guardrails): the state points out any that no request has submitted to you. It
also declares its case files (`[tests] case_paths`), data where its tests read
their expected results: adding a case is free, but changing or removing an
existing case requires your approval, like an expected value written in a
test.

## 3. The human's decisions

### The autonomy policy

`.socle/policy.toml`, modified by the human only:

1. Loosening a guardrail requires an approved request; tightening it is free.
2. Deleting a test or changing an expected value, in a test or a case file,
   requires an approved request.
3. The agent takes reversible and measurable decisions; it asks for those that
   are costly to undo.
4. An irreversible or external action is always asked for, except merging its
   own pull request when the policy allows it (section 4).
5. The memory is append-only.
6. A defect next to the current work goes to the backlog.
7. After three failures in a row, the agent stops and writes a request
   (`max_attempts`).
8. The agent never guesses an approval: it waits for the answer.

Its other settings: `[irreversible] bash` adds commands to refuse, `tools`
replaces the list of external tools refused, `prune_branches = false` takes
from the agent the deletion of its branches; `[human] keep_branches` names the
branches never to propose for deletion; `[handoff] week_ceiling` sets the
week's ceiling (section 5).

### Requests

**A request** reads on its own: its context opens with the project, the work
in progress and the question. A long request, beyond half its budget, an agent
that has subagents has read cold, by one of them that only has its text,
before asking you, and its recap gives the outcome.

- The base answers are the same everywhere: `approve` (the recommendation),
  `reject`, `insufficient-context`; a choice request adds its options.
- `approve` is the only answer that authorises an action reserved to the
  human.
- `insufficient-context` sends the request back to the agent, which rewrites
  it.
- From a terminal:
  `python3 .socle/socle answer D-NNNN <answer> --text "<text>"`.

**A change that comes before the answer.** A test the request names, deleted
or whose expected value changes, a protected file it cites, or a loosened
guardrail whose key it cites, may be written before your answer. If the
default branch requires the socle's CI, it is committed and pushed under the
request pushed as is, the CI refusing it until your answer, and you read it in
the pull request; otherwise, it waits for it in the agent's working tree.

**A decision in session.** A short question is answered in the conversation,
and the agent records it at once, word for word, like a request. What needs
context, approving a document included, comes as a request, with its link.
What you decide of your own accord, without its having asked (“delete this
test”), it records the same way, your exact text, with no question and no
answer to choose (`socle decision --unprompted`): the decision counts as
approved for what it names.

**The question of intent.** When a need's design is not settled, the agent
first asks you, in the conversation, in a few lines, the need as it
understands it, the choice that remains and its recommendation. It records
your answer, then writes the specification and the code in the same batch, the
specification first; what remains costly to undo then comes to you as a
request, a short one.

**Framing questions.** When your intention is missing on several points, the
agent asks open questions, each with its assumption, in a request. The answer
is free, in one or several messages (`answers`), or `approve` its assumptions;
the agent records it as is, then writes the specification that follows from
it.

### Protected files

The policy, the thresholds, the adapter, the hooks, the CI and the copy of the
engine are protected: a commit that changes them without approval is refused.
Your own change is approved with `python3 .socle/socle approve --text
"<reason>"`, then committed; this command is reserved to you.

**Through a request.** In a cloud session, without a terminal, the agent puts
a request that cites each changed protected file with its fingerprint (`socle
new request "<decision>" --protected` writes them in it), and you approve it
in the conversation; each file takes one line there, which the request's
budget does not count. A protected file you committed on a branch of your own,
from GitHub's web editor for instance, is requested before that branch is
merged, with its fingerprint there: `--protected --from origin/<branch>`.

**What the agent can put back.** It never writes to a protected file, except
to put it back as it was at the last commit when it changed it by mistake,
Claude Code's settings excepted, which you keep for yourself: `git restore
--source=HEAD --staged --worktree -- <path>` or `git checkout HEAD -- <path>`,
each path written out in full, or `rm <path>` for a file that appeared under a
protected path and that git does not track. Anything else is refused to it:
another commit, with or without `--`, a whole folder, a shell pattern or
variable, paths read from a file, a variable or a prefix before `git`, a
redirection to another protected file, and a file that is cited, itself or its
folder, by an approved request whose approved change is not committed yet, or
by a pending one already pushed, on any branch. Never pushed, you could not
read it, and the agent may undo what it cites, such as an update that cannot
leave, except in a repository with no known remote branch. A folder that is
only one word of a text copied between backticks, an expected value or an
output, is not cited there. The accepted risk: erasing a change of the human
in the working tree that they neither committed nor submitted in a request.

**Correcting a request** whose files are already committed but not pushed: the
agent undoes that commit (`git reset --soft HEAD~1`, then `git restore
--staged .`, which only touches the index), corrects and pushes the request,
then commits the files again.

## 4. The agent's work

### Running a batch

**Splitting.** From the brief, the agent writes a short specification and a
short architecture in the project's documentation: each choice as a decision,
each open question as a request. An open batch that still waits for more tasks
than one session carries, `[batches] max_tasks` of the guardrails (9 by
default), the state and the end-of-turn reminder say so, without refusing
anything: cut it into batches, or make it a milestone with its batches under
it. Lowering the threshold is free; raising it requires an approved request.

**The review.** Before delivering a batch that adds or changes a guardrail (a
check, a refusal, a hook), a format other parts of the project read, or more
than 150 lines of code and tests, the agent has it reviewed by a reviewer
without context, who gets the full brief (`python3 .socle/socle review`) and
tries to find fault with it against the “Done when” criterion of the batch's
tasks and, for a guardrail, its threat model, written before the code: what
the guardrail stops, what it lets through. Another batch that changes code or
a test, the agent rereads itself, its diff and the files touched, against its
tasks' criteria (`python3 .socle/socle review --short`, which refuses a batch
that touches a guardrail), and its recap says so. A specification,
documentation or memory alone get no review: you judge their intent.

**Its findings.** The agent fixes the blocking findings in the batch (a
contradicted criterion, a regression, a data loss, a bypass within the threat
model). It sends to the backlog those that matter and have been seen in real
use, or whose effect would be irreversible, as a task if their fix is clear,
as a need otherwise, and dismisses all the others, including a case imagined
and never seen, a slight nuisance or an unfounded finding; a dismissed one
comes back if it is seen. Its recap says how many, and why each is dismissed.
The review passes and their blockers stay in the batch's entry: a new session
that resumes it reads there where its review stands.

**The direction review.** Tracking the backlog says whether tasks move
forward, not whether they serve the project's goal. Every five closed batches
(`[direction_review] every_batches` of the guardrails), the state says the
direction review is due; it is also held when a milestone closes, or when you
ask for it. A reviewer without context receives its file (`python3
.socle/socle direction`): the window since the last review, what changed in
the backlog since then (entries opened and closed, needs reopened, batches
pushed back, the reserve), the files where the project writes its goal, its
own inputs, and the commands for the rest. Its own inputs are measures of the
project's domain, the strength of a game engine or the accuracy of a model,
that its adapter declares, each a command that reads measures already taken or
a file to read (the [adapters specification](adapters/README.md), its section
on the direction review's inputs): only the human writes them, like the whole
adapter.

It judges whether the effort goes towards that goal, and the substance: loops
from one batch to the next, blind spots, improvements nobody proposes. It
returns at most three suggestions, with their evidence, that the agent checks
and then gives you: you keep or set aside each one, and nothing enters the
backlog without your agreement. The review's journal entry carries the
`direction-review` field, from which the state counts the batches of the next
one, those that were open during the review included, once closed. Lowering
the rhythm is free; raising it requires an approved request.

### Delivering and merging

**Delivering.** By default, the agent does everything on one development
branch and keeps only one pull request open, to which each finished batch is
added. One pull request per task is chosen in the starting questions, or later
by telling the agent, which writes it as a fact of the memory.

**Merging by the agent.** By default, you merge the agent's pull request
yourself: the hook refuses it the merge, like the other external actions. For
it to merge its own itself, uncomment the `tools` line that the
`[irreversible]` section of the policy (`.socle/policy.toml`) carries as a
comment: the list of external tools the engine refuses, minus the merge. A
policy laid down before this option does not have it; the diff of the policy,
shown on the update that brings it, gives it. Only the human writes the
policy, and approves this change like any protected change. It then merges
only under four conditions: its own pull request only, never another
session's; the CI green on its head commit, which it gives; the review of the
last batch done and its findings handled; no request pending on its content.
After the merge, it checks the workflows the merge starts on the default
branch (a deployment, a publication…), and its recap says whether they
succeeded. The line freezes the list: a tool the engine later adds to its own
is not refused in the project until you have copied it into the line, which
the release note that adds it will say. Removing the line gives the merge back
to you.

**The merge commands.** The agent merges through its session's GitHub tool,
or, better, with `gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f
sha=<its head>`: the origin's repository, written out, and the head commit of
its pull request, which it has pushed, even if it has committed the next work
since; GitHub then merges only the pull request whose head it is. In a cloud
session, it also arms GitHub's auto-merge, while that head is still its last
commit, with `gh api -X PUT
repos/<owner>/<repo>/pulls/<n>/ccr/auto_merge`, and disarms it with `-X
DELETE`. Under any policy, it corrects the title and description of one of the
repository's pull requests: `gh api -X PATCH
repos/<owner>/<repo>/pulls/<n>`, with only the `title` and `body` fields. `gh
pr merge`, and any other `PUT`, `PATCH` or `DELETE` through `gh api`, stay
refused.

**Merging in auto mode.** Under this policy, the installer allows this one
merge command, for this repository, in Claude Code's settings, whose auto mode
would sometimes ask you for it again; when the policy changes after the
installation, the next update adds or removes it. A cloud session does not
read these settings: in auto mode, the hook therefore allows the merge itself,
in place of Claude Code's judge, when this command is alone in its call, in
this exact form, with at most `-f merge_method=<method>` before or after `-f
sha`, and GitHub says all the commit's checks finished and succeeded; a job
skipped by its condition holds nothing back, if another one succeeded. At the
slightest doubt, a check running, neutral or unreadable, it lets Claude Code
judge as without it, and tells the agent what held it back. Neither the review
nor the pending requests are checked there: the agent answers for them.

### Branches

**Tidying up.** The agent deletes itself its branches that the default branch
or its pushed working branch already contains (`socle prune-branches`), after
checking on the origin, at that very moment, that they have not moved and that
no pull request not merged yet starts from them; `prune_branches = false`,
section `[irreversible]` of the policy, takes this from it. The state reports
the others to you: yours that those branches already contain, those the origin
refused to let the agent delete, and those that have not moved for a week
without being merged, to deliver or to delete. If such a branch alone keeps a
commit the memory cites, the state first gives the command that tags it:
without it, the CI would no longer find it. It only proposes a branch the
origin still has, and reports a branch as kept by the working branch only if
the origin still has the latter; when the origin does not answer, it says its
list comes from the last fetch, and that `git fetch --prune origin` refreshes
it. Tell the agent about a branch to keep: it names it in the backlog entry
that says why, and the state no longer gives it to you while that entry is
open.

**Prototypes.** A prototype not meant to be merged is done on a disposable
branch, named `proto/…` (or with another prefix declared in `[branches]
disposable` of the guardrails). The socle's CI does not judge it on push, and
the dead references of a file it adds are only a warning there; the other
checks before commit and those of the session remain. Thrown away, it leaves
nothing in the default branch; once pushed, deleting it on GitHub is up to
you, and the state lists it among the branches to examine after a week without
activity. Merged, it goes through a pull request, whose CI judges it whole.

### The recap

An intervention of the agent that acted ends with two lines, “For you:” and
“Next:”, which the end of turn requires. They are written as text: a line in a
code block does not count, and an output the agent pastes there, like the
roadmap and its own “For you:” line, does not stand for a recap.

### Worktrees and subagents

An agent working in a worktree of the repository (a subagent, for instance)
cites there the entries it has just created: the pre-tool hook reads a
reference in the worktree of the file written or of the current directory, or
in the main copy where the session started. Its refusals hold for both trees:
refused in either, an action is refused. The end-of-turn and start hooks judge
the main copy.

### Skills

A project procedure that comes back, the agent writes as a skill in
`.claude/skills/<name>/SKILL.md`, with a journal entry. A skill is named like
its folder, says in its description when to use it, and stays under its
budget; a command it gives to run is judged as the hook would judge it. The
`socle-` prefix is kept for the socle's seven skills, laid by the installer
and protected:

| Skill | What it runs |
| --- | --- |
| `socle-batch` | a batch, from its announcement to its delivery |
| `socle-review` | the review of a batch |
| `socle-direction-review` | the direction review |
| `socle-request` | the requests, and what you say in session |
| `socle-handoff` | the handover to a new session |
| `socle-resume` | the resumption after a usage limit, in a cloud session |
| `socle-update` | the update of the socle |

## 5. The sessions

### The chaining

**Chaining sessions.** The session is the budget unit: at the end of a batch,
the agent chains the next one if its estimated cost fits in what remains of
the five-hour window and of the week, and if changing sessions does not pay
yet: a new session rereads less context at each call, but its resumption and
the handover cost about 5 million reread tokens. The agent compares, on the
estimated size of the next batch, what its conversation's context, read in the
session's transcript, would make it reread in addition (the `socle-batch`
skill, “Consumption”); two batches at most without a message from you.
Otherwise, as near a usage limit or before a long wait, it tidies up, then
hands over to a new session, in one of two modes.

- By default, in a Claude Code cloud session, the **scheduled session**: the
  agent creates the next session itself, which appears at once in your list of
  sessions with its title and start time, and schedules its prompt.
- The **prompt to copy**: you open a new session whenever you want, from one
  account or another, and ask there for the resumption: “resume”, “continue”,
  or any other message that says so. It is the mode of whoever has several
  accounts or wants to keep control, and the only one outside a cloud session.

**Changing the mode.** To change the mode, tell the agent (“switch to the
prompt to copy”, “go back to the scheduled session”): it writes it in the
directives, and switching to the prompt to copy cancels what is scheduled,
giving you the link of each cancelled session. To ask for the other mode just
once, say “manual” or “auto”, and your mode does not change: “manual” cancels
the scheduled session, whose handoff is resumed as is, from another account
for instance; “auto” makes the sessions chain until your next message, two
batches at most.

**The start time.** The next session does not start if its batch's cost does
not fit in what remains of the five-hour window, nor on a week at 75%: it then
waits for the reset. This week ceiling is set in the policy (`[handoff]
week_ceiling`); at 100, the week sets no bound, if you switch accounts
yourself when the quota runs out. The command that writes the handoff computes
this time, on the usage of the two windows that the agent reads in Claude Code
and the measured cost of the last batches, which the agent records at a
batch's start and closure (`socle start`, `socle close`) and notes in the
journal; the handoff states the figures it leaves on. A time you ask for
(“after the reset”) is written as is, in place of its own.

**When the chain stops.** The recap tells you to ask for the resumption when
nothing moves without you (a decision is up to you, for example), after two
batches run without a message from you, or if Claude Code refuses to create
the session. A session that ends its turn waiting for your answer first
prepares its handoff: you answer in the same session, or in a new one, by
writing “resume” there, then your answer. To stop a scheduled session
yourself: write "stop" in the session that scheduled it, or delete its task
from the list of scheduled tasks of your account and archive the session.

### The handoff and its guard

The agent writes its handoff in the memory (`python3 .socle/socle handoff
write`), commits and pushes it, before any merge: when it merges its pull
request itself, the handoff is its last commit, and nothing is pushed
afterwards, so that no session branch is left for you to delete. The new
session finds it and judges its guard (`python3 .socle/socle handoff check`):
it does not work if someone pushed to its branch since, if another session
wrote the project's memory since, or if another one already resumed it, and
says so; without a handoff, it says so too. An update of the socle, or other
work, already merged into the default branch without touching the batch of the
handoff, does not stop it: it first merges it into its branch. Accepted, it
continues the open pull request of its branch, which becomes its own: it
merges it if the policy allows the agent to; otherwise, you merge it.

### The size of the context

The computation of the chaining also holds at the start of a turn that resumes
an open batch on your message, less what a new session would reread to finish
the batch: the files the batch has already read, it would reread too. The end
of turn tells you the size of the context as soon as a turn of work costs more
there than in a new session, and tells the agent once. A batch done without
you holds in a single turn: beyond the same threshold, the pre-commit hook
tells the agent again on every commit, without refusing anything. The context
is read in the transcript: `get_session` gives it late.

### Session names, and their archiving

In a cloud session, the name of each session says what you have to do there:
`<status> <DD/MM HH:MM> · <repository> · <batch> · <subject>`, the time of its
start in yours (`[sessions] timezone` of the guardrails, which the agent
sets). The agent sets it at the end of each turn that acts (`python3
.socle/socle session-title`).

| Status | Meaning |
| --- | --- |
| ⏳ | scheduled, not started yet |
| ▶️ | the work goes on without you |
| ✋ | nothing starts again without you: a decision, an action or a blocker that the subject names |
| ✅ | finished, followed by “→ <time>” when a follow-up is scheduled |

A session woken by its scheduled handoff archives the finished sessions that
preceded it in the chain: your list keeps the finished session just before a
scheduled one. When you ask for the resumption yourself, the new session
archives the chain that wrote the handoff, including the one that was waiting
for you. A session that handed over is also archived when the platform credits
it with unpushed work, or when it still waits for a CI or a reminder, which
the next one takes over; a turn or a computation still running there keeps it
until its end. In both cases, the session then archives the other finished
sessions of the project, even if a question was waiting for you there: the
session that resumes gives it to you again. A session you open with no handoff
to take over, by pasting a report into it for example, also archives the
finished sessions of the project, on its first turn that acts; it leaves those
where an answer from you is awaited. To find them, both go back through the
list of your account, all projects mixed, up to a session of the project
already archived and created more than two days ago, four more pages at most.
A session opened for something else, while a handoff is waiting, archives the
one that wrote it if it already carries its work; otherwise it leaves it to
the one that will take it over, and tells you so with its link.

### Resuming after a usage limit

In a cloud session, two wake-ups, one per usage window, make the agent resume
five minutes after a limit that cut it off has lifted. They remain as long as
work remains to resume; a wake-up that fires with nothing to resume is checked
and told in one line, without starting the agent again. You find them in the
list of scheduled tasks of your account. Their reasons are below (section 10).

## 6. The checks and the hooks

### The checks

`python3 .socle/socle checks` lists them, `socle check --only <check>` runs
one. Each runs at the end of the turn, at commit, at push and in CI, unless
stated otherwise. What each one stops, and what it lets through, can also be
read, by subject, in [how it works](HOW-IT-WORKS.en.md).

**The memory**

| Check | What it requires |
| --- | --- |
| `memoire.format` | headers, layers, identifiers and statuses a script can read |
| `memoire.references` | every identifier, commit, file, link or path cited exists |
| `memoire.preuves` | a measured fact points to its proof, a refuted fact keeps its trace, a validated fact cites your answer |
| `memoire.lectures` | an `ID@fingerprint` citation designates a version that can really be read; a new decision, request or backlog entry proves what it read |
| `memoire.ajout-seul` | the journal and the decisions are not rewritten; a fact does not disappear |
| `memoire.retard` | code changed: so did the memory (end of turn) |
| `memoire.backlog`, `memoire.formes`, `memoire.ordre` | each backlog entry has its origin, its form, its order, and its boxes checked before it is closed |
| `memoire.reserve` | a need in the reserve has its reason, and the reserve is sorted when a milestone closes |
| `memoire.gabarit` | a new entry keeps nothing of its skeleton |
| `memoire.collisions` | an identifier also taken by the default branch is reported before the merge |
| `memoire.budgets` | each layer and the instructions file stay under their cap |
| `memoire.peremption` | active work that no longer moves is pointed out, as a warning |
| `demandes.contrat`, `demandes.reponses` | a request reads on its own; an answer bears on its exact text |

**The documentation and the instructions**

| Check | What it requires |
| --- | --- |
| `docs.correspondance` | code associated with a document changes: so does the document, or a waiver with its reason (end of turn and CI) |
| `docs.valeurs` | a value cited and linked to its source agrees with it |
| `docs.outillage` | every device of the repository is named in the documentation |
| `docs.copie` | the same content is not in two files |
| `instructions.source-unique` | a single instructions file is authoritative |
| `skills.contrat`, `skills.commandes` | a skill says when to use it, and has nothing run that the hook refuses |

**The tests**

| Check | What it requires |
| --- | --- |
| `tests.creux` | no test without an assertion, no tautological assertion, no test disabled without a reason |
| `tests.attendus` | no test deleted and no expected value changed without your approval |
| `tests.code-teste` | a public function added or changed is named by a test, or waived (end of turn and CI; a warning at commit) |
| `tests.regression` | a fix delivers a test that fails on the parent commit, verified by running it (CI, and a first time before the push) |
| `mutation.couverture`, `mutation.vivante` | every module has its cap of surviving mutants; the sweep still runs (CI) |
| `adaptateur.capacites`, `adaptateur.recouvrement` | no capability is omitted silently; no file has two adapters |

**The guardrails themselves**

| Check | What it requires |
| --- | --- |
| `cliquet.garde-fous` | no threshold loosened without an approved request that cites its key |
| `protege.fichiers` | no protected file changed without an approval of its fingerprint |
| `moteur.empreinte` | the engine is the one the installer laid |
| `hooks.configuration`, `hooks.trace` | the agent's hooks are declared, and fired for each of its commits (the trace: in CI) |

**Private names and the public copy**

| Check | What it requires |
| --- | --- |
| `prive.fuites`, `prive.termes` | no name of the private list in what may become public; removing one is up to you |
| `prive.mode-retire` | a project that keeps a private memory from an earlier version is told so, and what to do about it |
| `copie.perimetre`, `copie.fuites` | what leaves for the public copy is what the policy names, without a secret or a private name |

**Getting out of four refusals.** An expected value changes in a test or in a
case file: the request names the test, or cites the file. A fix without a test
that proves it, not pushed yet: the pre-push hook says so in time, and the
agent redoes the commit. Nothing left for the public copy (`copie.perimetre`,
`copie.fuites`, or `copie.envoi`, which the CI job that pushes the copy
reports): the policy is not approved as it is, its list covers what stays
private or forgets a test, a file carries a secret or a private name, or the
key is missing. The project keeps a private memory from an earlier version,
which the socle no longer reads (`prive.mode-retire`): choose with the agent
between keeping it, by staying on version 0.3.2, and doing without it.

### The agent's hook

**What the agent's hook judges.** The agent's hook stops the mistakes of a
cooperative agent before they take effect. It judges the shell forms an agent
writes in its work, for every effect; for what nothing catches afterwards
(deleting the project or a directory that contains it, an irreversible
external action), it also refuses what it cannot read. A cooperative agent
does not try to get around its guardrails.

The hook does not model all of bash: a write to a protected file in a form one
writes only to get around it (an `eval`, `IFS`, a path built on the fly in
another language) is outside its model, as are forms that escape it (an
unknown part that is itself `..`, an option set by the shell's profile, a
variable Claude Code sets only for its hooks…); the guarantee is then the
protected-files check, at the end of the turn, at commit and in CI.

**Doing what the agent cannot do.** Pushing to the default branch, publishing,
setting up a service, deleting a remote branch, setting a tag (in a cloud
session, the agent only pushes its own branch): the agent records it in the
backlog with how to do it, and the state lists it under what is up to the
human. An approved request changes nothing about it: the action is yours.

**What it also refuses**, before the tool takes effect: an invented reference,
a SHA completed from memory, a stale identifier; a “validated” fact without your
answer; a request that does not read on its own; an answer in your place; a
private name; `--no-verify` on the project's repository; a question put in the
agent's question widget; a wait in the foreground, which would hold back your
messages.

**A path the shell writes.** The hook expands it, as best it can, as the shell
would (variables, patterns, braces, `~`, `cd`, `pushd`), from the agent's
current directory, assuming a subshell, a substitution or a pipeline passes
nothing on to what follows. A path it cannot expand (a variable it does not
know, `$(…)`) is refused if the directory that the part written out in full
before it names, moved up by the `..` that follow it, is in the project or
contains it: write it out in full, or under a directory outside the project
(`/tmp/…`). A command it cannot judge (more than 10,000 characters outside the
bodies of its heredocs, more than 32 parentheses or braces open at once, a
judgment that crashes or takes over 5 seconds) is refused if it can write:
split it. The script of a `python3 -c`, and the one a heredoc gives to python
(`python3 - <<'EOF'`), are judged by the protected files they cite written out
in full or that the arguments following them name, if they read them
(`sys.argv`), and such an argument it cannot expand (`"$X"`), as a written
path; a script python reads from a file is not judged.

**Deleting the project.** It refuses the deletion of a directory that contains
the project, by `rm -rf ..`, an `mv`, a `git clean` or a `find` that deletes
from such a directory, or gives its list to `xargs rm` (`find .. -maxdepth 0 |
xargs rm -rf`), the destination of an `rsync --delete`, the sources of an
`rsync --remove-source-files`, the path of a `git worktree remove`, a `python3
-c` or a heredoc's script that passes it written out in full to
`shutil.rmtree`. It refuses that of the project itself by these other programs
(a subagent removing its own worktree, `git worktree remove .`, or by the end
of its path, which git looks up first among its worktrees: `git worktree
remove agent-x`), and that of the project by a `find` that starts from its
root with no name or path filter guarding what it deletes (`find . -delete`,
`find . -type f -delete`, `find . -delete -name '*.pyc'`, whose filter comes
after the action). A directory next to the project, and a directory of the
project, stay free (the orchestrator, at the root, removes a subagent's
worktree).

**A `git push`** is judged likewise on its expanded arguments: `F=--force; git
push $F origin x` is a force push, and an argument it cannot expand (a
variable it does not know, a substitution, a function's arguments) is refused:
write the branch out in full. Three substitutions are the exception, `$(git
branch --show-current)`, `$(git rev-parse --abbrev-ref HEAD)` and `$(git
symbolic-ref --short HEAD)`, bare, quoted, in backticks or through a variable:
they stand for the current branch, which the push then targets (`git push -u
origin "$(git branch --show-current)"` passes from a working branch, and is
refused from the default branch), unless the same command changes directory,
repository or branch before the push (`cd`, `git -C`, `git checkout`, `git
switch`).

### The end of turn

The `Stop` hook runs the checks again, and the fast steps of the adapter if
code or a test changed. Red, it sends the agent back to work; at the third
attempt, or on a failure that nothing changed, it lets the turn conclude and
gives you the report, which the commit and the CI still refuse. Green, it
judges the last message: its two recap lines, its links, its language, the
roadmap. A link you could not follow does not restart the turn on its own: the
end of turn tells you, and the agent receives it on the next turn.

### The git hooks

**What the git hooks judge.** The pre-commit hook judges each `git commit`;
commit-msg, its message. `git revert`, `git cherry-pick` and `git merge` do
not run the pre-commit hook: for an agent commit, prepare-commit-msg gives the
same judgment, then, except for `git merge`, which git follows with
commit-msg, that of its message; refused, the commit leaves its changes in the
index, and `git commit` resumes it. A merge commit is judged against the base
it will have once made. During a `git rebase`, prepare-commit-msg judges
nothing, and `git am` runs none of these hooks: their commits are judged at
push, by the pre-push hook, which judges the range being sent, then in CI.
Each judges with the guardrails and the adapters of what it judges, the index
or the commit being sent, not with those the working tree keeps uncommitted.
Your own commits go only through the hooks git runs.

**The pre-push hook** also runs the fast steps of the adapter, unless each
commit being sent changes only the memory, and replays the tests of the fixes
being sent, three minutes at most in all. Deleting the remote branch of
unmerged work does not reset its range: it judges what follows from the last
commit this clone pushed there.

**Waivers.** `Waive-doc: <reason>` and `Waive-test: f, g — <reason>`, in the
last paragraph of the message, hold for that commit alone; the CI reads them
and displays them.

## 7. The CI, the durations and the thresholds

**When the CI runs.** The socle's workflow judges every pull request, on each
push to its branch, and every push to the default branch or of a tag. A branch
without a pull request is therefore judged by the hooks alone, until it opens
one: judging it on push too ran the CI twice on the same commit, and a private
project paid its minutes double. GitHub starts nothing for a pull request in
conflict with its base, as long as the conflict remains. GitHub allows no
expression for the default branch: the installer writes its name, which the
origin gives it; if it changes name, run the installer again; until then, a
direct push to it is not judged. When it cannot know that name, it says so,
and lets the CI judge every push, as it does with a public copy, whose only
job starts on push.

**The self-test in CI.** The socle's self-test injects known defects into a
test project, and verifies that the checks catch them: its verdict does not
depend on the project. The CI therefore runs it when the engine, its lock or
the socle's workflow changed, and on the default branch; otherwise, it says in
one line that it does not run it, and the job keeps its name, which the branch
protection requires. A more recent push cancels the runs of the previous one,
never on the default branch.

**The mutation sweep.** Every week, a workflow runs the adapter's mutation
tool, module by module, and compares the survivors with the cap of each
(`[mutation.caps]`). A module not swept yet enters it “to measure”; the first
sweep prints its cap, to copy. A cap exceeded opens an issue. A sweep that
GitHub has put to sleep, or that has not run for fifteen days, breaks the CI,
and the state tells you where to re-enable it.

**The duration of the steps.** Each verification that runs a step of the
adapter (`verify`, `verify --fast`, the CI) prints its duration at the end of
its line, then the total. That of the fast steps has a threshold, `[verify]
fast_max_seconds`, 300 seconds by default: beyond five minutes of waiting, a
subagent loses the cache of its conversation. When a run runs them all and
they pass (`verify --fast`, the end of turn, the pre-push hook), it keeps
their total and the longest one in a local file, under `.socle/trace/`; a run
where a step fails does not replace the previous one. Beyond the threshold, a
warning, never a failure, gives the total, the threshold and the longest step
with its duration: at the end of that run, on the line of a verification that
does not run the steps again, and in the state, as long as the last complete
run exceeds the threshold. The pre-push hook lets the push go and says it on
its error output, which the agent reads in that of `git push`. The end of turn
does not block for it: it tells you, and tells the agent only when it already
blocks for another reason; otherwise the agent reads it at its next `verify
--fast` and in the state. The CI prints the durations, without a threshold: it
runs on another machine.

**The thresholds.** `.socle/guardrails.toml` holds the settings of the checks:
memory size budgets, mutation caps, correspondences between code and
documentation, third-party files, case files and specifications, rhythm of the
direction review, size of a batch, cap of the startup. Each one is commented
there. Tightening them is free; loosening them requires an approved request, a
value that nothing compares (`nan`) included. A project without a source file
runs neither build nor tests, and `verify` says so.

## 8. Upkeep of the socle

### Updating

**The version.** Its number says whether to update: the last digit goes up for
fixes that ask nothing, and can wait; the second one, when the update is worth
it or asks for something. At the start of a session, the state reads the
published versions; when one of them is worth it, the agent tells you in every
recap, on a line of its own right before “For you:”, and installs it only if
you ask. To dismiss it, tell the agent: it records your words in the journal,
and brings it up again only at the next version. Nothing shows when up to
date, offline, or in a project whose origin is not online. A project's version
can be read in `.socle/engine.lock`, on GitHub too.

**What the installer does when run again.** The project's files are never
overwritten. The diff of the policy is shown, in one line when each of its
lines had already been shown at the previous update (those you wrote on
purpose). The installer prints the [release notes](CHANGES.en.md) that the
project's engine copy did not have, all of them if it had none, with what each
change does to the project and what the agent must do: in full those that ask
something; of those whose “To do” is “nothing”, the title alone, their text
staying in the file it names. The commit message it proposes names their
identifiers, for the agent that did not see the update go by. The one
exception, a copy of a maintained adapter that the project has not adapted is
refreshed; an adapted copy is kept, and the installer says when its maintained
adapter has changed: the agent then proposes to carry the corrections over,
through a request.

**New settings.** An update keeps the project's guardrails as they are, and
names the settings that have appeared in the template since: the agent
declares there the ones the project needs, such as its specifications and its
case files (section 2), once the new engine is committed. Before that, the CI
judges with the old engine, which does not know them and counts them as
loosening. If the socle's section, which is regenerated, makes `AGENTS.md`
exceed its budget, the installer says so: tighten the project's own part, or
raise the budget through an approved request.

**The protected files of the update.** They are approved with `socle approve`,
or through a request (section 3). Pushed alone first, the request is judged by
the CI with the previous engine, which may still count these lines and refuse
it: that refusal stops once the protected files are committed, with the new
engine. If the default branch requires the socle's CI, the agent commits and
pushes these files as soon as the request is pushed: the CI stays red until
the approval, and you read them in the pull request before answering. A
guardrail the update forces to loosen goes the same way if the request cites
its key.

**What the hook refuses.** The installer aimed at an equipped project in
another mode than its lock's, or at a target written through a variable: the
update keeps the mode, and its target is written out in full.

**Without the skill.** The `socle-update` skill runs the update, from the
clone to the pull request. A copy of the engine that does not have this skill
yet reads it in the clone of the socle:

```text
Update the socle of this repository: clone its public repository without adding it to the session (git clone --depth 1 https://github.com/theodubus/socle /tmp/socle), then read /tmp/socle/socle/templates/skills/socle-update/SKILL.en.md and follow it.
```

### Replacing the adapter

The main adapter, `.socle/adapter.toml`, is protected. Run again on an
equipped project with `--adapter <file.toml>` of its language and of another
text, the installer keeps it, and names each protected file that the
replacement will change, the adapter and the socle's workflows generated from
it, with its new fingerprint. The agent puts a request that cites each one on
its own line and gives the file to read, committed with it or copied out; you
approve it in the conversation. Run again afterwards from the project with the
same `--adapter` (`python3 .socle/socle install --target . --adapter
<file.toml>`: the same engine, hence the same fingerprints), the installer
finds the approved request that cites its path and the file's fingerprint, and
replaces it; the end of turn, the commit and the CI recognise it under that
request. The agent writes no protected file, and the CI does not go red
between two steps. A copy for another language, `.socle/adapters/<name>.toml`,
is replaced another way: you remove it, then the agent runs the installer
again.

### Removing the socle

No command does it, and the hook refuses the protected files to the agent: it
is up to you, in a terminal.

1. On GitHub, no longer require the CI “Socle — verify, checks, self-test”: it
   will not run any more, and would block every merge.
2. Unplug the git hooks: `git config --unset core.hooksPath`, in each clone.
3. Delete `.socle/`, the `socle-*` skills of `.claude/skills/`, and the
   `socle*.yml` workflows of `.github/workflows/`.
4. Remove the socle's hooks from `.claude/settings.json`, its lines from
   `.github/CODEOWNERS`, and its section from `AGENTS.md`, between the
   `socle:debut` and `socle:fin` comments.
5. Commit. `memory/` is plain text: keeping it or not changes nothing in the
   code.

### Reporting a socle defect

What the socle does wrong in your project, the agent notes in the backlog as
soon as it sees it (`python3 .socle/socle new defect "…"`), or when you tell
it. At the end of the batch or of an update, right away if the defect blocks,
it gives you under “For you” a single link, which `socle defects` returns, and
which opens an issue already filled in, in the repository where the socle is
fixed. You do not have to tell the agent: that repository marks each defect it
receives, and the agent sees it; until then, the state gives the link again in
every session. Tell it only if the defect took several links, if your project
is not online or if its name is private. A name from the project's private
list goes into no link. If nothing got in the way, there is nothing to pass
on.

### Measuring a session

`python3 .socle/socle consumption` reads the transcripts Claude Code keeps for
the project (under ~/.claude/projects/, one folder per project; another folder
is given as an argument), and says what the session cost, by day and by model,
the main conversation and the subagents apart, and what made it cost: the size
of the context read again at each call, the resumptions after a pause, the
compactions, and what the socle injects into it. `--session <id>` keeps one
session (the name of its `.jsonl` file), `--day YYYY-MM-DD` one day. The cost
is weighted at the public price, an assumption that options change; readings
of the five-hour window, given by `--point INSTANT,SHARE`, say what a point of
the limit is worth. The report carries only aggregates, never a text of the
conversation. Under another agent than Claude Code, the command finds nothing
to read.

## 9. A private project

### Keeping a private name out of the code

In a private repository whose code may become public, the names never to write
there (a client, a code name) go into `.socle/private-terms.txt`, where the
agent adds them with `socle private term <term>`. The checks refuse a file
that contains one, variants included (`acme_corp`, `AcmeCorp`), or whose name
contains one; the memory may cite them. Removing one is up to you. In a public
repository, this list would itself publish these names. A project with a
public copy says what leaves: the list then judges only that.

### The public copy of the code

**A public copy for the CI of a private project.** GitHub counts the CI
minutes of a private repository (2,000 a month on a free account, for all its
private repositories), not those of a public one. When they are not enough,
the project can stay private, memory and history included, and run its tests
in a public repository that receives only its code. Choose it if everyone may
read that code; a private repository whose CI fits in its minutes gains
nothing from it.

- *What leaves*: the files named by the policy's list, the socle's engine and
  the adapters, on each push, in one commit without history, with a fixed
  author and message. Everything else stays, a new folder included. Nothing
  leaves until you have approved the policy as it is; changing it asks for your
  approval again.
- *What never leaves*, even if named: the memory, the agent's instructions, the
  policy, the workflows. A recognisable key or a name of the private list stops
  the copy, and so does a file that cannot be read again.
- *What everyone reads*: that code, and the log of the tests, with what they
  print. Private content written in a code file would leave with it, and what
  has been read cannot be taken back: the hook before the push names each file
  that leaves for the first time. In a binary file (an image, a sound), nothing
  looks for private names.
- *What runs there*: the adapter's steps, and nothing else. A test it designates
  and the list forgets stops the copy: no CI would run it any more. Tests that
  another workflow of the project runs stay in the private repository, with
  their minutes.
- *What it costs*: one to two private minutes per push, for the checks. The
  mutation sweep, too long, is no longer scheduled. The copy leaves from the CI
  of the private repository: with the minutes used up, or a payment declined, it
  no longer leaves. The billing page says which
  (https://github.com/settings/billing).
- *Day to day*: nothing changes. The agent reads the verdict of both halves
  with `python3 .socle/socle public-copy result --wait`; the page of the pull
  request shows only the checks, not the tests.

The agent carries out the set-up; three actions are yours, one at a time:

1. Create the public repository, empty, without a README: https://github.com/new
2. Give it the list of what leaves. It writes it in the policy through the
   installer, shows you every file concerned, and you approve in the
   conversation:

```sh
python3 .socle/socle install --target . --public-copy <owner>/<name> --public-copy-paths "src/**,tests/**"
python3 .socle/socle public-copy files
```

3. Create a key, on a computer, which the agent never sees:

```sh
ssh-keygen -t ed25519 -N "" -C "socle, public copy" -f socle-copy
```

   The content of `socle-copy.pub` goes into the deploy keys of the **public**
   repository (`https://github.com/<owner>/<name>/settings/keys/new`), with
   “Allow write access” ticked. That of `socle-copy` goes into the secrets of
   the **private** repository
   (`https://github.com/<owner>/<project>/settings/secrets/actions/new`), under
   the name `SOCLE_PUBLIC_COPY_KEY`. Then delete both files. This key opens the
   copy only.

The first push checks it: without a key, or with a read-only one, the CI fails
and says so. To stop: remove the `[public_copy]` section from the policy, run
the installer again, then delete the public repository and the secret of the
private one.

## 10. Why these rules

The socle section of `AGENTS.md` and the socle's skills are loaded whole
at every use: they state the rule, and what justifies it is read here.

**The socle section of `AGENTS.md`.** If the state was not injected when a
Claude Code session started, its hooks are not loaded (the session started
outside the project root; `socle state` says so at the top, and the
pre-commit hook then refuses the commit). An instruction from the human is
also written in the journal: a compaction may lose it. A decision that
needs context is never put in the agent's question widget, where the human
reads raw text with no links to follow (the hook refuses it). A prototype
not meant to be merged is done on a disposable branch: the CI does not
judge it on push. Before concluding, `python3 .socle/socle verify --fast`
passes (the `Stop` hook checks it). The state computes what is up to the
human; the `Stop` hook refuses to conclude without the two lines. A file
to read, or a pull request, is given by its link: the human reads in the
conversation or on GitHub, not in the agent's container. The end of turn
also recalls it for what “For you” gives them to do: a branch to delete,
with the repository's branches page, a file, with its permalink or its
edit page (`socle url --edit <path>`). What the agent
never does, hooks refuse: complete a SHA from memory, invent an identifier or a
reference: the hook refuses them; bypass a hook (`--no-verify`): the
agent's hook refuses it on the project's repository, and the CI runs
everything; ask the human a question in the agent's question widget: the
hook refuses it.

**The `socle-batch` skill.** A batch leaves only once its blocking
findings are fixed: once pushed, a decision and a journal entry are no
longer rewritten. The agent waits for the CI of the pushed commit
(`gh run list --commit <sha>`): the "CI" line of the state follows the
head. It waits in the
background, control handed back: in the foreground, a message from the
human would stay queued for as long as it lasts.

**The `socle-resume` skill.** A usage limit of the account, over five
hours or seven days, cuts the session off; the agent then resumes only at
the human's next message: two wake-ups make it resume when the limit
lifts. A wake-up is never armed in the past: it would fire at once. A
reset read that is not more than a minute ahead belongs to a closed
window: the wake-up is then armed at the bound. During a wait with a
bounded time, the wake-ups remain, each pushed back after that time if it
fell before: refused, that turn resumes when the limit lifts. A turn cut
off or refused removes nothing: that is what makes it resume. The
wake-ups remain from one turn to the next: arming them at the start of
every turn and removing them at its end cost about one tool call in ten
of a sitting; a wake-up that fires with nothing to resume costs less, one
check and one line, and the check on waking makes it harmless. A turn
that ends waiting for the human, with no batch in progress nor bounded
wait, still removes its own: kept, they fired days later in a finished
session, and the next session could only report them; and a turn arms
them only when it leaves work to resume: a batch in progress, a subagent,
a background command, an awaited CI. The wake-ups left
by an archived session of the same repository, a session disables on its
own, and says so. On waking
from work the human had interrupted, the agent says in one line that the
end-of-turn check refuses on failing checks, without touching it or
re-arming: relaunched on the same tree, it lets the turn conclude. The
human stops everything by writing "stop" in the session, or deletes the
wake-ups from the list of scheduled tasks of their account
(claude.ai/code/routines).

**The `socle-request` skill.** A request is read once the context is
lost: it stands on its own. The lines of its cited elements that carry
only a protected file to have approved, its path and its new fingerprint,
need no description and do not count in the request's budget. The human's
answer is recorded, committed and pushed at once: the human no longer sees
it pending. An answer is only relayed to a request pushed as is: the human
must have been able to read it. A request that the answer
`insufficient-context` sends back is rewritten as a new request that cites
it; the state then no longer says to rewrite it. Content the human
approves in session is first written in the repository, and the decision
designates it: without it, the decision keeps only the question and the
answer, and the content is lost.

**The `socle-handoff` skill.** The handoff is committed and pushed; the
next session, from one account or another, finds it and judges its guard.
The prompt to copy is the mode of whoever has several accounts or wants to
keep control. The scheduled session gets the work branch for
`outcome_branch`, without which the new session has nowhere to push. The
created session appears at once in the human's list of sessions, under its
title, ready for review while it waits for its wake-up. The wake-ups of
`socle-resume` remain, in both modes: a session cut off before tidying up
resumes when the limit lifts.
