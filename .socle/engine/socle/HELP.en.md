# The socle, on the human's side: user guide

What there is to do, and to say to the agent, in a project equipped with the
socle. This guide is also shown by `python3 .socle/socle help`. How the tool
works, and how far to trust it: [how it works](HOW-IT-WORKS.en.md). The detail
of a rule, a setting or a rare case: [the reference](REFERENCE.en.md).

Almost everything is done by talking to the agent. The commands quoted here
run at the project root; without a terminal, the agent runs them. A **cloud
session** is a Claude Code session that runs on Anthropic's machines, opened
from the website or the app. On your own machine, everything works the same,
except the automatic chaining of sessions, their resumption after a usage
limit, and their names.

| To | See |
| --- | --- |
| equip the project | [1. Getting started](#1-getting-started) |
| move the project forward | [2. Giving the agent work](#2-giving-the-agent-work) |
| know what is done and what comes next | [3. Knowing where the project stands](#3-knowing-where-the-project-stands) |
| settle what the agent asks | [4. Answering the agent](#4-answering-the-agent) |
| give it more, or less, latitude | [5. Setting what it does alone](#5-setting-what-it-does-alone) |
| the occasional actions | [6. Upkeep](#6-upkeep) |
| a check fails | [7. When a check refuses](#7-when-a-check-refuses) |

## 1. Getting started

The installation itself is on [the home
page](https://github.com/theodubus/socle), in French. Right after it, once
only; with the prompt of that page, the agent carries out the first two steps
and opens the pull request, the rest is yours:

1. Describe the project. `python3 .socle/socle init --brief <document>
   --repo` archives a brief and surveys what the repository already holds.
   Without a document, `--repo` alone; in an empty repository, no option.
2. Install the test tools of the language (pytest, for instance) where the
   agent works: the installer gives the commands. In a cloud session, the
   socle installs them by itself in every later session.
3. Commit and push, then merge the pull request of the installation.
4. Protect the default branch on GitHub (repository settings, “Rules”).
   Require the CI “Socle — verify, checks, self-test” before any merge:
   without it, a red CI does not prevent merging. Also tick “Block force
   pushes” and “Restrict deletions”. In the general settings, “Automatically
   delete head branches” deletes a merged branch by itself. A private
   repository of a free account does not have these rules: a red CI shows
   there, and it is up to you not to merge.
5. Open a new session. The agent gives you the link of the starting
   questions: the goal of the project, its confidentiality, the agent's
   autonomy. Answering `approve` accepts all the proposed answers; otherwise,
   one answer per question.

A project that already has code is installed with `--adoption`: the defects it
already has are recorded and do not prevent working, only new ones fail. The
old ones are fixed when you ask the agent to. A project in several languages
gets one setting per language, with nothing to do. The particular cases, a
language in a subfolder, a journal to bring over, a folder other agents work
on: [the reference](REFERENCE.en.md#1-installing-and-initialising).

## 2. Giving the agent work

Ask for work as usual. The agent already knows where the project stands:
there is no need to remind it.

| What you write | What happens |
| --- | --- |
| “add the PDF export” | The agent asks, if need be, one question about what you want to obtain, then does the work and reports to you. |
| “write the specification of the export” | It writes it in the project's documentation and submits it to you. |
| “continue” or “resume” | It picks up where the previous session stopped. |
| “do the export first” | It records the priority, and no longer changes it on its own. |
| “from now on, commit messages in English” | It writes it in the directives, word for word: every session will receive it. |
| “for this session, do not touch the interface” | It holds to it until the session ends, not beyond. |
| "stop" | It stops, and schedules nothing afterwards. |

**The vocabulary of the work.** The backlog has four forms of entry. A
**need** (`B-`) is a defect to fix or a feature to add; a **task** (`T-`), a
deliverable that serves a need; a **batch** (`L-`), the tasks carried out and
reviewed together; a **milestone** (`JA-`), the needs that serve one goal.
The agent creates and closes them; you only have to say what you want.

**The pace.** As long as it can move forward without you, the agent carries
on. It announces each batch before starting it: one message is enough to stop
or redirect it. It delivers on a single open pull request, which you merge
whenever you want, once its CI is green. Look there for what no check judges:
is it really what you wanted, and are your words copied there exactly?

**The recap.** Each intervention ends with two lines. “For you:” says what is
up to you, each item understandable on its own, or “nothing”. “Next:” says
what the agent will do and what it is waiting for.

**A prototype.** To try an idea without committing to it: “make a prototype of
the export”. The agent does it on a separate branch, `proto/…`, which the CI
does not judge and which nothing obliges you to keep.

## 3. Knowing where the project stands

**Asking for “the roadmap”** gives what is being done, the milestones that
come next, and what is up to you. It is computed from the backlog at each
reading; nobody keeps it up to date. The agent also gives it on its own at the
end of each batch. For example, where `NNNN` stands for the real numbers:

```text
The roadmap of Fou — 27 November

Now
 ▶ Finish adopting the socle (L-NNNN)
   need: Adopting the socle (B-NNNN)
     left: Move CLAUDE.md into
           AGENTS.md (T-NNNN)

Next
1. [1/4] Ship the N10 network (JA-NNNN)
         ✓ 1 need closed
         · Measure N10 against N8 (B-NNNN)
         · Ship N10 in the binary (B-NNNN)
         · Place the engine on the CCRL
           list (B-NNNN)
2. [0/3] Tune the search with SPSA (JA-NNNN)
3. [0/2] Speed up the search (JA-NNNN)
4. [0/3] New network architecture (JA-NNNN)

For you: Copy the training data to a hard
         drive (B-NNNN)
In reserve: 12 needs, 2 of them high priority
```

`[1/4]`: one need closed out of the milestone's four. ▶ is being done, ✓ is
done, · will come. The reserve keeps the needs that no milestone carries yet.

The whole roadmap, at a glance, reads in a terminal with
`python3 .socle/socle roadmap`, and on the page of each CI run. With
`--format markdown`, the same text comes in a code block, the one of the
conversation.

**Asking for a reason.** “Why did we choose SQLite?”: the agent finds it in
the decisions or the journal. Everything can also be read without it, in
`memory/`: the facts (`canonical.md`), the directives (`directives.md`), the
decisions, the journal, the backlog.

**Reading the full state**: `python3 .socle/socle state`, the commit, the CI,
the next batch, the ready tasks, the needs to split or to close, what is
waiting for you.

**Reading a session's name.** In a cloud session, it starts with what there is
to do there: ⏳ scheduled, ▶️ at work, ✋ waiting for you, ✅ finished.

## 4. Answering the agent

The agent decides alone on what is easily undone and can be measured. The
rest comes to you in one of these forms; in every case, you answer in the
conversation, and the agent records the answer word for word.

**A request.** A decision costly to undo, a test to delete or change, a
threshold to loosen. The agent gives its link: it reads on its own, even after
weeks, and ends with the possible answers.

| Answer | Effect |
| --- | --- |
| `approve` | the recommendation applies; it is the only answer that authorises the agent to do what the request names |
| `reject` | nothing changes |
| `insufficient-context` | the agent rewrites it; to choose as soon as it cannot be understood |
| an option, if the request offers some | the agent follows it; it does not authorise it to change a test, a threshold or a protected file, which only `approve` allows |

A comment can always come with it: “approve, but start with the export”.
Without an answer, nothing it asks for is done: the agent carries out what
does not depend on it, then stops and tells you.

**The question of intent.** Before work whose shape is not settled, a few
lines: the need as the agent understood it, the choice that remains, its
recommendation. One sentence answers it.

**Framing questions.** Several open questions, when the intention is missing
on several points, each with the agent's assumption. Answer freely, or
`approve` the assumptions. “Ask me your questions about this need” calls for
them.

**The suggestions of a direction review.** Every five batches, a new reviewer
judges whether the effort goes towards the project's goal, and returns at most
three suggestions, with their evidence. Say of each one whether you keep it or
set it aside: nothing enters the backlog without that. “Hold a direction
review” asks for one at any time.

**An action it has no right to take**: publishing, setting up a service,
deleting a remote branch that is not merged yet. It is under “For you”, with
its link or its command, and stays there until it is done.

**Answering later, or elsewhere.** In a new session, write “resume”, then the
answer: the agent finds the question again.

## 5. Setting what it does alone

### Chaining sessions

In a cloud session, a conversation that has grown heavy is expensive: the
agent tidies up, then a new session takes over. There are two modes.

- **Automatic**, the starting setting: the agent creates the next session
  itself, and schedules it at the time the usage limits allow. It stops after
  two batches without a message from you, or when nothing moves without you.
- **Manual**, which the agent also calls “the prompt to copy”: you open the
  next session yourself, whenever you want, and write “resume” there. Useful
  with several accounts; it is the only mode outside a cloud session.

| What you write | Effect |
| --- | --- |
| “from now on, manual” | manual mode becomes the project's setting; what was scheduled is cancelled |
| “from now on, automatic” | back to the starting setting |
| “manual” or “auto” | the other mode, for this once only; “manual” also cancels the session already scheduled |
| “not before 9 pm” | the next session leaves at that time |
| "stop" | in the current session: the agent stops, and the session it scheduled is cancelled |
| “resume” | in a new session: the work starts again, even from another account |

**If “resume” is refused**, the session says why: most often, someone pushed
to the branch or wrote the memory since. Then tell it what you want; it knows
the state of the project. A pull request merged in the meantime does not get
in the way.

### Merging by the agent

By default, you merge. For the agent to merge its own pull requests, once
their CI is green, uncomment the `tools` line of the `[irreversible]` section
in `.socle/policy.toml`, then approve this change (below). Removing the line
gives the merge back to you. Its conditions:
[the reference](REFERENCE.en.md#delivering-and-merging).

### The other settings

| To | What |
| --- | --- |
| have one pull request per task, instead of a single one | tell the agent |
| space out or bring closer the direction reviews (every five batches) | `[direction_review] every_batches` in `.socle/guardrails.toml` |
| let scheduled sessions go further, or less far, into the week's usage limit (75% at first) | `[handoff] week_ceiling` in `.socle/policy.toml` |
| have the agent no longer delete its already merged branches itself | `prune_branches = false` in `.socle/policy.toml` |

Making a threshold stricter is free; loosening it, more widely spaced
direction reviews included, requires your approval. The policy itself is
written only by you.

### Approving a protected change

The policy, the hooks, the socle's CI, its engine, its skills and the adapter
(the file that says how to build and test the project's language) are
protected: without your approval, a commit that changes them is refused.

- **You change them**, in a terminal:
  `python3 .socle/socle approve --text "<reason>"`, then commit.
- **You change them, from GitHub's editor**: commit on a branch of your own,
  then give its name to the agent, which puts the request to approve.
- **The agent changes them**, for an update for instance: it puts a request
  that names each file, to read in the pull request.

### Having a skill written

“Make a skill of publishing a version”: the agent writes the procedure in
`.claude/skills/`, and will follow it whenever it applies. It also writes some
on its own, when it goes through a procedure for the second time.

## 6. Upkeep

**Updating.** When a version is worth it, which its second digit says, the
agent says so in each recap, right before “For you:”. Writing “update the
socle” is enough: it installs the version, applies what its notes ask for, and
puts a request for the protected files. Your files and your settings are kept.
“Not this version” dismisses it: it brings it up again only at the next one.

**Reporting a socle defect.** An unfounded refusal, a wrong step: say so to
the agent, which notes it anyway as soon as it sees it. It then gives a link
to an issue already filled in, in the socle's repository: read it over, it is
public, then send it. You do not have to tell the agent: that repository marks
each defect it receives.

**Keeping a private name.** In a private repository whose code may become
public, “the client's name must appear nowhere in the code”: the agent enters
it in a list, and any file that contained it is refused, except the memory,
which may cite it and would be published with the repository. Removing a name
from the list is up to you.

**Linking a document to the code it describes.** “Link docs/api.md to
src/api”: afterwards, changing that code without that document is refused,
unless the commit says why.

**Running the CI of a private project without paying.** If everyone may read
the code, its tests can run in a public copy, the memory staying private. “Set
up the public copy of the code”: the agent guides you through the three
actions that are yours. What leaves, what stays:
[the reference](REFERENCE.en.md#the-public-copy-of-the-code).

**Measuring what a session cost.** When a Claude Code session used up its
usage limits faster than expected, or before changing the way a batch is run:
`python3 .socle/socle consumption` reads the transcripts of Claude Code and
says what it cost.

**Removing the socle.** No command does it; it is up to you, in a few steps:
[the reference](REFERENCE.en.md#removing-the-socle). The memory, plain text,
stays readable without it.

**Committing yourself.** The same checks apply: a public function added is
named by a test, or waived in the commit message (`Waive-test: f — <reason>`);
a fix brings a test that fails on the previous commit.

## 7. When a check refuses

Each refusal says what it saw and how to get out of it. Most are for the
agent, which fixes them alone. After three attempts, it stops and tells you.
Those that may come to you:

| Refusal | Meaning | What to do |
| --- | --- | --- |
| `protege.fichiers` | a protected file changed without approval | from you: `socle approve`; from the agent: approve its request, or reject it |
| `cliquet.garde-fous` | a threshold was loosened | restore it, or approve a request that cites it |
| `tests.attendus` | an expected value changed, or a test disappeared | approve a request that names the test, or restore it |
| `tests.code-teste` | a public function has no test | write the test, or `Waive-test:` in the commit |
| `tests.regression` | a fix has no test that proves it | not pushed yet, the agent redoes the commit; already pushed, approve a request that names the commit |
| `docs.correspondance` | code changed without the document linked to it | update it, or `Waive-doc:` in the commit |
| `mutation.vivante` | the mutation sweep, which tries the tests every week by damaging the code, no longer runs | re-enable it in GitHub's Actions tab |
| `prive.fuites` | a private name entered a file that may become public | the agent rephrases; only you remove a name from the list |
| `copie.perimetre`, `copie.fuites`, `copie.envoi` | nothing left for the public copy | the agent corrects the file; the list, your approval and the key are yours |
| `hooks.trace` | a session worked without its hooks | open a new session, at the root of the repository and on it alone |

Tell the agent about a refusal that seems unfounded: it does not bypass it, it
notes the defect (“Reporting a socle defect”).

**If the agent does not seem to know the project**, the session probably
started outside the root of the repository, or with a second repository: its
hooks are not loaded. Open a session on the repository alone.

## Useful commands

| Command | Effect |
| --- | --- |
| `help` | this guide |
| `state` | the project's state |
| `roadmap` | the project's roadmap: now, the milestones that follow, what is up to you |
| `answer`, `decision` | answer a request, record a decision, from a terminal |
| `approve` | approve your own protected changes |
| `verify --fast` | run the checks and the fast tests |
| `consumption` | what a Claude Code session cost |
| `install`, `init` | install or update the socle, describe the project |

With `--help`, `python3 .socle/socle` lists them all.
