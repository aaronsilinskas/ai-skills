---
name: setup-home
description: "Set up or audit the home where agent sessions start, or register a project with add <path>. Run after /setup-matt-pocock-skills."
argument-hint: "[add <path>]"
disable-model-invocation: true
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*)
---

# Setup home

Make this repo a **home**, or keep an existing home in step.

- **Home**: the git repo where agent sessions start, holding the project registry and the rules those sessions follow.
- **Project**: a GitHub repo that sessions started in the home work on, the home itself included.
- **Project registry**: the `projects/` folder in the home, one page per project.

GitHub always hosts the code: every project's repo, the home's included, is on GitHub.
The issue tracker varies, and is whatever `/setup-matt-pocock-skills` recorded in `docs/agents/issue-tracker.md`.

You make the judgements and talk to the user; every read and every write is a named script of this skill's.
The order is fixed: explore, send the summary, ask, confirm, and only then write.

**Modes.**

- **Set up or audit**, `/setup-home`: one path serves a new home and an existing one, and each section proposes only what the home lacks.
- **Add a project**, `/setup-home add <path>`: registers one more project (step 1).

**Reruns.** Every write is idempotent: a section or part is **in step** when its read finds the state its own write leaves, and an in-step one proposes nothing.
So a rerun after a full run asks nothing and writes nothing, and one after a partial run proposes only what is left.

**What it leaves alone.**
It builds on the output of `/setup-matt-pocock-skills`, which is user-invoked: when that output is missing, tell the user to run `/setup-matt-pocock-skills`, then run this skill again.
The issue tracker's setup is that skill's: this skill reads `docs/agents/issue-tracker.md` and `docs/agents/triage-labels.md` and never writes either.

**Scripts and seeds.** The scripts are in [scripts/](scripts/) and the seed files the writes come from in [seeds/](seeds/), both in **this skill's folder**, `${CLAUDE_SKILL_DIR}`.
The files this one points you to name that folder unexpanded, as the `CLAUDE_SKILL_DIR` variable: use this folder's path there; where it is unexpanded here too, outside Claude Code, it is the folder holding this file.
Run a script from the repo's root, by that path with `sh`, passing its inputs as arguments: `sh "${CLAUDE_SKILL_DIR}/scripts/<name>.sh" ...`.
Type that full path in every call, never a relative one or one held in a shell variable: only the full path is pre-approved, so any other form asks the user for permission.
Each script's header comment lists its arguments and every line it prints; this file says what to do with each output.
`scripts/lib.sh` is the scripts' shared code, which they source themselves.

## Process

### 1. Choose the mode

Find the repo's root with `git rev-parse --show-toplevel`, and run every command from there.
An invocation starting `add` is add mode: read [add-project.md](add-project.md) now and follow it in place of steps 2 to 6.
Any other invocation runs the full set-up or audit.

Done when you know the mode.

### 2. Explore

Run the checks of **Prerequisites** first; when they stop the run, report what they found and end there.

Then class the issue tracker; this prints `GitHub Issues` or `other`, and is the whole read of `docs/agents/issue-tracker.md`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/tracker.sh"
```

Only **Workflow labels** depends on the class, and its project parts on each project's own.

Then explore one section at a time, in the order **Sections** lists them, running each script a section reads with in a Bash call of its own, and reading only the scripts and seeds that section names, so each output stays short enough to read whole.
Record what you find as a state, never as a failed command: a part whose file is absent takes the state **missing**, even where its read prints `absent`, and a file the skill can't parse, such as a settings file that is not JSON, is a finding of its section, proposed for no write and listed under **Left for you**.

Done when you know the tracker's class and each section's current state and what it would propose.

### 3. Send the summary

The **summary** is a gate: the user's map of the whole home, sent on every run, a new home, an audit and a rerun where every row is in step alike.
Fill this template, one row per section and part in the order **Sections** lists them, every row on every run:

```markdown
Tracker: <GitHub Issues | other>

| Section | Part | State | Notes |
| --- | --- | --- | --- |
| <section> | <part, or blank for a one-part section> | <in step / missing / differs / skipped / finding> | <what is missing or differs, why it is skipped, or the finding> |
```

The tracker line comes first so the user can correct a wrong reading before any question.

Each row's **State** is one value:

- A part with items in more than one state, such as labels both missing and differing, takes the first of **missing**, **differs** and **finding** that it holds, and its Notes count each, such as "7 missing, 4 differ".
- A part that is in step because there is nothing for it to hold says so in its Notes, so it doesn't read as the file holding it, such as **Folder access** with no project registered besides the home: "no project to open yet".

Send the filled summary as a message in a turn of its own, before any question: the turn holds no question tool call, and ends on the line "When you say you're ready, I'll ask the questions.", worded so the user sees nothing is waiting on an answer yet.
The one exception is a summary with nothing to ask, every row in step, skipped or a finding: it ends on a line saying there is nothing to ask, and the end report of step 7 follows in the same turn.

Done when the summary has gone out in a turn of its own, with no question asked in it.

### 4. Ask, section by section

Begin only after the summary message has gone out, in an earlier turn.

Take the sections in the order **Sections** lists them.
Each question covers one section, or one part of a section whose parts are confirmed on their own, and carries that section's or part's full draft.
Batch the questions: one call to the question tool holds up to four of them, in that order, each with its own preview.
With more than four to ask, send each later batch only once the user has answered the batch before it.

- Lead each question with the recommended answer, so the user can accept it in a word.
- A section or part that is **in step** or **skipped** asks nothing: the summary reported it.
- Show the **draft** in the question, in full: each new file's proposed content, each existing file's diff, and each command the section would run, written out as it will run with its values filled in, such as each `gh label create`.
  The user confirms only what they have read, so a one-line description of a file or a command is a summary, not a draft.
  Put the draft in the recommended option's `preview`, which Claude Code's `AskUserQuestion` shows as monospace Markdown; with a question tool that has no preview, send the draft in a message just before the question.
- Take each file's draft from its section's `--print` command, which writes it to stdout and leaves the home alone: show that output for a new file, or pipe it to `diff -u <file> -` for an existing one, so every diff is built from the file as it is in this run.

Done when every section or part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft before it is written.
Collect every section's answer first: nothing is written, and no command that changes the home or a GitHub repo runs, until every presented section is confirmed or declined.
A section or part the user declines stays as it is, and the end report lists it under **Left for you**.

Done when every presented section is confirmed, as drafted or as the user edited it, or declined.

### 6. Write

Write what each confirmed section proposed, and run its commands, in the order **Sections** lists them.
Every write is the script its section names, so each run writes the same bytes: a script writes a seed with only its placeholders filled, so the written file can't drift from the seed.
Only an edit the user made to a draft is applied by hand, to the file after its script writes it, unless the section's write takes the edited value as an argument, as **Check**'s does.

Each write script tests the home again just before it writes, so run the write straight away and record what it prints: `already held:` is a skip; `changed since read: <file>` wrote nothing, so leave the file and list it under **Left for you**; any other failure goes to the end report with its message.

Done when every confirmed section's files are written, skipped as already held, or left as changed since read, and each of its commands has run or failed with its message recorded.

### 7. Report

Close the run with the report **End report** describes.

Done when the end report has gone out with every part **End report** asks for.

## Prerequisites

Before any section, settle whether the skill may run here and whether the home is new, then check every prerequisite.

### Nested home

A home stands apart from every other: homes never reference each other, so a repo inside another home is refused, though a linked worktree inside the repo's own main checkout passes.
This prints `refused:` and the reason, or `ok`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/nested.sh"
```

On a refusal, tell the user this repo sits inside another home, naming neither that home nor its path, and that the fix is to make the home in a repo outside every home.
Then stop: run no check or section, and write nothing.

### New home

The **home path** is the root as a home writes it into its own files: from `~` when the root is under the user's home folder, so it holds no user name, and absolute otherwise.
A **new home** is one whose `projects/` holds no readable page naming the root, the same test as **Project registry**'s home's page; any other home is an existing one, and both run the same sections.
This prints `new home` or `existing home`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/new-home.sh"
```

### Checks

The check tests presence only, never a version, a lock file or a lock hash, so an upstream update or the install layout never fails it.
How a home installs its skills is the home's choice (project or user scope, copied or linked, vendored with a lock file, or a plugin), so this skill reports each missing set with the install the user runs, and leaves installing to the user.

The seed list, [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md), has one row per skill set the home needs, with its marker skill and how to install the whole set; the user grows it by adding rows.
A set is a whole: its marker skill stands for it, and only the whole set's install is offered.

First read the markers; this prints one per line:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/prereqs.sh" --markers
```

Look each one up in the skills this session lists, as `<skill>` or `<plugin>:<skill>`: each marker found there is a present set.
Then run the check, passing the markers you found as its arguments, or none when the session lists none of them, such as:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/prereqs.sh" setup-matt-pocock-skills to-idea
```

It looks for the other markers in the skills folders, and prints `ok`, or one line per missing prerequisite.
On `ok`, go on.
On anything else, read [missing-prerequisites.md](missing-prerequisites.md) now and follow it: it reports every fix in one message, and the run stops there.

The script parses the `origin` URL without printing it, since an HTTPS remote can carry a token; keep that URL out of every message and command too.

Done when the run is refused as nested, or nothing is missing and you know whether the home is new, or the user has the full list of what is missing and its fixes and the run has stopped.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.
Steps 2, 4 and 6 take them in this order, one at a time: read a section's file when a step reaches that section.

1. **Project registry**: [project-registry.md](project-registry.md).
2. **Settings**, with its parts **Folder access** and **git stash deny rule**: [settings.md](settings.md).
3. **`.gitignore`**: [gitignore.md](gitignore.md).
4. **Workflow labels**, with its **Project labels** parts: [workflow-labels.md](workflow-labels.md).
5. **Home rules**, with its parts **`## Home` section** and **CLAUDE.md import**: [home-rules.md](home-rules.md).

## End report

Close every run with one report.
A run that ends early reports only why: the prerequisites' list of fixes when they stopped the run, the refusal when the home is nested, and the reason when add mode refused or stopped.
Otherwise the report holds the parts below, in this order; leave out a part with nothing in it, except **Written**, which says "Nothing written" on a run that wrote nothing.

- **Written**: each file created or changed and each command run, such as a `gh label create`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, one line for all of them; in add mode, the project's parts that were already in step.
  The prerequisites are a gate, not a section, so they have no entry.
  A skipped **Workflow labels** part goes here too, the home's or a project's, saying why it was skipped.
- **Left for you**: each part the user declined, and each finding no section fixed, with the action that fixes it: the page to repair and what is wrong with it, the page key to set to GitHub's answer, each page's `check` left unset with several candidates, naming them, the page name to settle by renaming one of two projects, the link with no page to remove, the settings file to fix by hand, each file a write left as `changed since read` for the user to settle, the labels whose update was declined, in one line, and each `gh label` command that failed, with gh's message.
- **Skill problems**: each fault of this skill met during the run, such as one of its scripts failing or printing a wrong result, a command it built wrong, or an instruction that didn't fit the home.
  Say what happened and how the run worked around it, and ask the user to report it as an issue on `aaronsilinskas/ai-skills`.
  These are the skill's to fix, so they stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR** and **Skill installs**: run this, on every run that reaches the report:

  ```sh
  sh "${CLAUDE_SKILL_DIR}/scripts/pending.sh"
  ```

  When it prints only `pending: none`, leave both parts out; **Skill installs** shows only on a run that wrote the home, and only with an `untracked install:` line.
  Otherwise read [commit-and-installs.md](commit-and-installs.md) now and write both parts as it says.
- **Restart**: when the run changed `.claude/settings.json`, tell the user that the new folder access and deny rule apply from the next session started in the home, since a session reads its settings once, at its start.

Done when the report holds every write, every in-step section or part, every leftover and every skill problem of this run, and its commands name real files.
