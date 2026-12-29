@@SECTION_PROJET@@

## Socle: memory, documentation and tests

This repository uses the socle (version and fingerprint: `.socle/engine.lock`).
This file says **how** to work;
**where the project stands** is computed, and is never written by hand.
Messages, recaps, requests and memory: in English, even if the tool prompts in another language.

### At startup, and after every compaction

`python3 .socle/socle state` prints the derived state, then the essentials
of the memory. Under Claude Code, the `SessionStart` hook does it on its own; under
another agent, run it first. Nothing that is not in it is established.
What the human wrote themselves since the agent's last commit, the state
lists: cite it to them in the next reply, by its identifier and its link. A first message that asks to resume or continue, whatever its form
("resume"), first looks for the handoff: `git fetch --prune origin`,
then `python3 .socle/socle handoff check`, whose steps it follows; the
`socle-handoff` skill is loaded on a refusal of the guard, or to write a
handoff.

If the state was not injected when a Claude Code session started, its
hooks are not loaded: tell the human before any work, push nothing, and
never write a Claude Code setting yourself to restore them.

An instruction from the human given in the conversation, that holds beyond
the turn (a rule, a preference, a prohibition), is written into the memory
before going on, in the directives (`socle new directive`), with its exact
text, and in the journal; a decision is written as a decision, an
expectation as a `blocked` need. A word that holds only for the session is
written, dated, in the active work and in the journal, never as a
directive; once the session is over, it no longer holds and leaves the
active work. Before relying on a directive, its exact text is read.

### The memory, in `memory/`

| Layer | Where | Rule |
| --- | --- | --- |
| Canonical | `memory/canonical.md` | facts with status and proof; only changes with a new proof |
| Active | `memory/active.md` | work in progress, next steps; rewritten, kept short |
| Directives | `memory/directives.md` | the human's directives, exact text unchanged; lifted by an approved request |
| Decisions | `memory/decisions/` | one ADR per file, the project's only decision register; only its status changes afterwards |
| Journal | `memory/journal/` | one dated entry per event; append only; no future step for the human |
| Backlog | `@@BACKLOG@@` | four forms, each with its prefix: need `B-` (“Satisfied when”), task `T-` that names its need (“Done when”), batch `L-` of tasks, milestone `JA-` of needs; ordered by `after`, with their priority (the state computes the ready tasks); closed by `socle close`: status, reference, filing |
| Requests | `memory/requests/` | human decisions in a queue, under the contract of the skill `socle-request` |

An entry: `## F-NNNN — title`, then a line `> status : measured · proof : commit:<sha>`.
Statuses of a fact: `measured` (with `proof`), `assumed`, `refuted` (struck
through, with `refutation`), `validated` (with `validation : D-NNNN`, after
the human's answer). Full format: `@@MOTEUR@@/socle/FORMAT.md`.
An identifier is computed (`python3 .socle/socle new <type> "title"`), it is
never guessed. In case of conflict, the order of authority is: the code and
the tests, then the canonical memory, then the journal.

### Autonomy policy (`.socle/policy.toml`, changed by the human only)

1. **Loosening a guardrail** (`.socle/guardrails.toml`) requires an approved request; tightening is free. Declaring third-party files, which no check judges (`[thirdparty] paths`), loosens.
2. **Deleting a test or changing an expected value**, in a test or a declared case file, requires an approved request, or a specification the human changed themselves and that names the test; an ADR written by the agent is not enough.
3. **Design decision**: reversible and measurable, the agent decides and writes an ADR; costly to undo, ask.
4. **Irreversible or external action** (force-push, push to the default branch, publication, remote deletion except `socle prune-branches`, spending): always a request. The hook refuses it.
5. **Memory**: append only; "refuted" requires a measurement reference; "validated" is only written after the human's answer.
6. **Scope creep**: a neighbouring bug goes to the backlog, it is not fixed, unless it blocks.
7. **Repeated failure**: checks red after three attempts, stop and escalate with a request that sums up.
8. **Approval required**: queue the request, work on something else, never guess.

### Human decision requests

A decision that belongs to the human is put as a request, which reads on its
own once the context is lost, and whose link is given in the conversation.
The human answers in the conversation; the agent records their answer word
for word, never choosing it, and copies it into the journal. A decision that
needs context, approving a document included, is always written as a
request. What the human settles
in the conversation, of their own accord or on a short question, is
recorded at once in the same way, in session. A ruling made "for now", or
under a condition the human judges, does not by itself set a subject
aside: the question goes back to them. How: the skill `socle-request`. A need whose design is not settled first
asks its question of intent, in a few lines, in the conversation; its
specification and its code are then done in the same batch.

### Reading the memory on demand

Startup only injects the state, the active work, the directives in force,
the titles of the facts and the last ten decisions, under a cap; what a `!! cut` line says is
missing is read at once. The rest is read as soon as it is needed:

- a cited identifier (`F-`, `C-`, `B-`, `T-`, `L-`, `JA-`, `ADR-`, `D-`, `J-`) is read before relying
  on it: `python3 .socle/socle show <ID>`, which also gives its fingerprint;
- before a design decision, `socle show --index decisions` says whether it
  has already been made: it is not reopened without a new fact;
- before opening a backlog entry, its index (`socle show --index
  backlog`) says whether it already exists;
- why something is the way it is: the journal (`grep -rn "<word>"
  memory/journal/`);
- the roadmap, when the human asks for it: paste into the reply the output
  of `python3 .socle/socle roadmap --format markdown`.

Reading is proven: a new decision, request or backlog entry cites what it
read with its fingerprint (`ADR-NNNN@xxxxxxxx`, `read : decisions@…`,
`read : backlog@…`); a directive, everywhere. A stale or invented fingerprint is refused; the entry
must be read again. `socle new` puts in the index fingerprint.

### Skills

A rare procedure has its skill, loaded on its description:
`socle-request` (requests), `socle-batch` (running a batch), `socle-handoff`
(handing over to a new session), `socle-review` (the review of a batch),
`socle-direction-review` (the direction review), `socle-update`
(updating the socle) and `socle-resume` (in a cloud session, at every
turn that acts: resuming after a usage limit),
laid by the installer in `.claude/skills/` and protected; another agent
reads their `SKILL.md` there.

A project procedure that comes back is
written as a skill the second time, in `.claude/skills/<name>/SKILL.md`: a
name without the `socle-` prefix, a header with `name` (the
folder's name) and `description`, and a
journal entry that says so. A skill says how to do something, the memory
what is and why: it copies nothing from it. Its commands, in code blocks,
are judged as the hook would judge them; a command not to run is cited in
the text.

### Delivering the work

The agent chains the ready tasks without waiting for a message. It first announces the batch, not
necessarily everything that is ready, then gets
going; at the end of the batch, it chains the next one if the session
allows it, and stops when all that remains waits for a decision of the
human. It does not change a priority the human gave. A need
without an open task is first split into tasks. The batch is formed by
sweeping the whole open backlog; a task opened later joins the next
batch whose rule applies, never the one in progress. It is kept in
the backlog (`socle new batch`) and run following the `socle-batch`
skill. Before the push of a batch that adds or changes a guardrail, a format
other parts read, or more than 150 lines of code and tests, it has it
reviewed by a reviewer without context, against the “Done when” of its
tasks; another batch, it rereads itself (the `socle-review` skill). Before its code, a need
writes its specification if it is not settled, its threat model if it adds
or changes a guardrail (its `## Threat model` section, or the decision it
cites). Only blocking findings are fixed in the batch;
another goes to the backlog if it matters and was seen in real use, or
if its effect would be irreversible; otherwise it is dismissed, and comes
back if seen.

By default, everything happens on one development branch, with only one
pull request open at a time: each finished batch is added to it, the
human merges it whenever they want, and the branch then starts again from
the default branch. If the policy allows it (the guide, “Merging by the
agent”), the agent merges its own itself, under the conditions of the
`socle-batch` skill. One pull request per task, only if the human chose
it. A new session that finds another
session's pull request open asks the human to merge it first, or to let
it continue on it; started from a handoff that its guard accepts,
it follows the guard's steps, which say which pull request becomes its
own. A prototype not meant to be merged is done on a
disposable branch, named with a prefix of `[branches] disposable` in the
guardrails (`proto/` by default).

### Before concluding

- `python3 .socle/socle verify --fast` passes; `verify` runs everything.
- If code changed, the memory did too: active work, journal, backlog.
- If code tied to a doc changed (`[[docmap]]` in the guardrails), the doc changes in the same work, or the commit that changes this code carries the trailer `Waive-doc: <reason>`, which covers that commit only.
- A single commit per command, `git revert` included: the second is refused.
- A fix (title `fix:` or trailer `Fixes: T-NNNN`) delivers a test that fails on the parent commit.
- A public function added or changed is named by at least one test, or a commit waives it by name with its reason (`Waive-test: f, g — <reason>`). Existing code found without tests: the test is written right away if it is within the scope of the work, otherwise a need goes to the backlog.
- An action only the human can take (refused by the hook, a service setting, a file they hold) goes to the backlog with `for : human`.
- A defect of the socle itself, seen during the work, is noted at once: `python3 .socle/socle new defect "…"`; the human sends it through the link that `socle defects` returns, given at the end of the batch, or right away if it blocks.
- **Every intervention that acted ends with a recap, then two lines**: `For you:` — what is up to the human, pending decisions and actions to take, or "nothing", never a proposal they may ignore —, each item understandable without the agent's reasoning (what it is, why, what their answer changes), and `Next:` — the proposed next step (next milestone, what remains before it), what the agent will do of its own accord and what it is waiting for (a CI run, a match: what, and until when). The state computes what is up to the human.
- **A file to read, or a pull request, is given by its link**: `python3 .socle/socle url <path|ID>` gives the permalink, once the file is pushed; a pending request is cited with its link, a link by its full address, a repository path between backticks in full, a bare name without them. A path in another repository is written `repo:path`, the repository linked in the project by its address, or declared in `[references] repos` of the guardrails.

### Never

- complete a SHA from memory, invent an identifier or a reference;
- write to a protected file (policy, adapter, engine lock, hooks, CI, human answers), nor by an inline script a text that cites its path: the write or edit tool writes it;
- answer on the human's behalf (`socle answer` without `--relayed` and a quote), or run `socle approve`, which is for the human only;
- bypass a hook (`--no-verify`);
- ask the human a question in the agent's question widget.

### What runs on its own

| Where | What |
| --- | --- |
| `.claude/settings.json` | Claude Code hooks: `SessionStart` (derived state; in a cloud session, the adapter's tools), `PreToolUse` (refusals), `Stop` (end-of-turn checks) |
| `.socle/git-hooks/` | git hooks: `pre-commit` (fast checks), `prepare-commit-msg` (`Socle-Hooks`, `Socle-Hooks-Since-Commit` trailers), `commit-msg` (as warnings, a function with neither test nor waiver, a fix without a test, an agent commit without its hooks), `pre-push` (`verify --fast` on the last commit, the pushed range judged as in CI) |
| `.github/workflows/socle.yml` | CI: adapter capabilities, all checks against the base, socle self-test, the project's roadmap as summary |
@@LIGNE_MUTATION@@
| `.git/socle/hooks.log` | local trace of every hook that fires, not versioned, shared by all worktrees |

List of checks: `python3 .socle/socle checks`.
