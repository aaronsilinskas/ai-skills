---
name: setup-home
description: "Set up or audit the home where agent sessions start, or register a project with add <path>. Run after /setup-matt-pocock-skills."
argument-hint: "[add <path>]"
disable-model-invocation: true
---

# Setup home

Make this repo a **home**, or keep an existing home in step.

- **Home**: the git repo where agent sessions start, holding the project registry and the rules those sessions follow.
- **Project**: a GitHub repo that sessions started in the home work on, the home itself included.
- **Project registry**: the `projects/` folder in the home, one page per project.
- **Root**: the home's checkout root, `git rev-parse --show-toplevel`. Run every command from there.

GitHub always hosts the code: every project's repo, the home's included, is on GitHub.
The issue tracker varies, and is whatever `/setup-matt-pocock-skills` recorded in `docs/agents/issue-tracker.md`.

**Modes.**

- **Set up or audit**, `/setup-home`: one path serves a new home and an existing one, and each section proposes only what the home lacks.
- **Add a project**, `/setup-home add <path>`: registers one more project; read [add-project.md](add-project.md) in place of steps 2 to 6.

**What it leaves alone.**
It builds on the output of `/setup-matt-pocock-skills`, which is user-invoked: when that output is missing, tell the user to run `/setup-matt-pocock-skills`, then run this skill again.
This skill reads `docs/agents/issue-tracker.md` and `docs/agents/triage-labels.md` and never writes either.
The seeds in [seeds/](seeds/), in this skill's folder, are the data every write comes from.

## Rules

These hold in every step and section.

- **In step.** A section or part is in step when the home already holds what its write would leave, and an in-step one proposes nothing. So a rerun after a full run asks nothing and writes nothing.
- **Drafts.** Build each draft as the file's whole proposed content, in a scratch folder outside the home (`mktemp -d`), and copy the file's current content beside it as you read it. Show a new file's draft whole, and an existing file's as `diff -u <file> <draft>`.
- **Seeds verbatim.** A draft from a seed is the seed with only its placeholders filled. An edit keeps every other line, key and entry of the file as it is, in order.
- **Changed since read.** Just before each write, test the file again: it must still be absent, or still equal the copy you read (`cmp`). When it is not, write nothing to it and list it under **Left for you** as changed since read. Otherwise write the confirmed draft as it is.
- **Origin URL.** An HTTPS remote can carry a token, so never print the `origin` URL or put it in a message or a file. Read a checkout's GitHub repo only as `owner/repo`, through this pipeline, which prints nothing for an origin that is not GitHub's:

  ```sh
  git -C <folder> remote get-url origin | sed -nE 's#/$##; s#\.git$##; s#^(git@github\.com:|ssh://git@github\.com(:[0-9]+)?/|https://([^@/]+@)?github\.com/)([^/]+/[^/]+)$#\4#p'
  ```

- **Home path.** Write a folder into the home's files from `~` when it is under the user's home folder, so it holds no user name, and absolute otherwise.
- **Same folder.** Two folders are the same when they are equal with a leading `~` expanded and trailing `/` dropped, or when `cd <folder> && pwd -P` prints the same for both.

## Process

### 1. Choose the mode

An invocation starting `add` is add mode; any other runs the full set-up or audit.

Done when you know the mode.

### 2. Explore

Run **Prerequisites** first; when they stop the run, report what they found and end there.

Then class the home's **tracker**: **GitHub Issues** when the first line of `docs/agents/issue-tracker.md` that isn't blank is `# Issue tracker: GitHub`, and **other** otherwise.
Only **Workflow labels** depends on it.

Then read each section's file in the order **Sections** lists them, and find its state.
A part whose file is absent is **missing**.
A file you can't parse, such as a settings file that is not JSON, is a **finding** of its section: propose no write for it, and list it under **Left for you**.

Done when you know the tracker's class and each section's state and what it would propose.

### 3. Send the summary

The **summary** is a gate: the user's map of the whole home, sent on every run, a rerun where every row is in step included.
Fill this template, one row per section and part, in the order **Sections** lists them:

```markdown
Tracker: <GitHub Issues | other>

| Section | Part | State | Notes |
| --- | --- | --- | --- |
| <section> | <part, or blank for a one-part section> | <in step / missing / differs / skipped / finding> | <what is missing or differs, why it is skipped, or the finding> |
```

- A part with items in more than one state takes the first of **missing**, **differs** and **finding** that it holds, and its Notes count each, such as "7 missing, 4 differ".
- A part in step because it has nothing to hold says so, such as **Folder access** with no other project: "no project to open yet".

Send the summary in a turn of its own, with no question, ending on "When you say you're ready, I'll ask the questions."
When every row is in step, skipped or a finding, end instead on a line saying there is nothing to ask, and send the end report in the same turn.

Done when the summary has gone out in a turn of its own.

### 4. Ask, section by section

Begin only after the summary went out, in an earlier turn.

- Ask one question per section, or per part where a section's parts are confirmed on their own, in the order **Sections** lists them. Batch up to four in one call of the question tool, and send each later batch once the user has answered the one before.
- A part that is in step or skipped asks nothing.
- Lead each question with the recommended answer.
- Put the full draft in the recommended option's `preview`: each new file whole, each diff, and each command written out as it will run, such as each `gh label create`. The user confirms only what they have read, so a one-line description is not a draft. With a question tool that has no preview, send the draft in a message just before the question.

Done when every part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft; the edited draft is the one written.
Nothing is written, and no command that changes the home or a GitHub repo runs, until every presented part is confirmed or declined.
A declined part stays as it is and goes under **Left for you**.

Done when every presented part is confirmed or declined.

### 6. Write

Write each confirmed part, and run its commands, in the order **Sections** lists them, under the **Changed since read** rule.
Record each command that fails, with its message, for the end report.

Done when every confirmed part is written, left as changed since read, or failed with its message recorded.

### 7. Report

Close the run with the **End report**.

Done when the end report has gone out with every part it asks for.

## Prerequisites

### Nested home

Homes never reference each other, so refuse a repo inside another home.
Walk each folder above the root, skipping the repo's own main checkout (the folder holding `git rev-parse --git-common-dir`), so a linked worktree inside it passes.
A folder holding a `projects/` folder and an `AGENTS.md` or `CLAUDE.md` with a `## Home` line is another home.

On a refusal, tell the user this repo sits inside another home, naming neither that home nor its path, and that the fix is to make the home in a repo outside every home.
Then stop: run no check or section, and write nothing.

### New home

A **new home** has no readable page in `projects/` whose `path` names the root (see [project-registry.md](project-registry.md)); any other home is existing.
Both run the same sections.

### Checks

Check presence only, never a version or a lock file: how a home installs its skills is the home's choice.

1. **Skill sets.** [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md) has one row per skill set the home needs, with its marker skill. A set is present when the session lists its marker, as `<skill>` or `<plugin>:<skill>`, or the marker is a folder in `.claude/skills/` or `.agents/skills/`, in the root or the user's home folder.
2. **`/setup-matt-pocock-skills` output.** A `## Agent skills` line in `AGENTS.md` or `CLAUDE.md`, and `docs/agents/issue-tracker.md` and `docs/agents/domain.md`. `triage-labels.md` is no prerequisite: that skill writes it only with the `triage` skill installed.
3. **gh.** `gh auth status` succeeds.
4. **Origin.** `origin` exists and the **Origin URL** pipeline prints an `owner/repo`, which `gh repo view <owner/repo>` reaches; skip the reach test while `gh` is signed out.

When anything is missing, read [missing-prerequisites.md](missing-prerequisites.md) and follow it: the run stops there.

Done when the run is refused as nested, or nothing is missing and you know whether the home is new, or the user has every missing prerequisite and its fix and the run has stopped.

## Sections

Each section reads, proposes and writes only its own files.
Steps 2, 4 and 6 take them in this order; read a section's file when a step reaches it.

1. **Project registry**, with its parts **Page**, **README link** and **Check**: [project-registry.md](project-registry.md).
2. **Settings**, with its parts **Folder access** and **git stash deny rule**: [settings.md](settings.md).
3. **`.gitignore`**: [gitignore.md](gitignore.md).
4. **Workflow labels**, with its parts **Labels**, **Doc** and one **Labels: `<page name>`** per project: [workflow-labels.md](workflow-labels.md).
5. **Home rules**, with its parts **`## Home` section** and **CLAUDE.md import**: [home-rules.md](home-rules.md).

## End report

A run that ends early reports only why: the missing prerequisites and their fixes, the nested-home refusal, or why add mode refused or stopped.
Otherwise the report holds these parts in this order, leaving out an empty one, except **Written**, which says "Nothing written" on a run that wrote nothing.

- **Written**: each file created or changed and each command run, under its section.
- **In step**: the sections and parts with nothing to change, in one line, each skipped part with why.
- **Left for you**: each declined part, each finding with the action that fixes it, each file left as changed since read, the label updates declined, in one line, and each failed command with its message.
- **Skill problems**: each fault of this skill met during the run, such as an instruction that didn't fit the home, with how the run worked around it. Ask the user to report it as an issue on `aaronsilinskas/ai-skills`. These stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR** and **Skill installs**: read [commit-and-installs.md](commit-and-installs.md) and write both parts as it says.
- **Restart**: when the run changed `.claude/settings.json`, tell the user its changes apply from the next session started in the home, since a session reads its settings once, at its start.

Done when the report holds every write, in-step part, leftover and skill problem of this run, and its commands name real files.
