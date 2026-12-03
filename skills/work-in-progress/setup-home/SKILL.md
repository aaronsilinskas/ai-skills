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
Only an edit the user made to a draft is applied by hand, to the file after its script writes it.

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

### Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys, in this order:

- `path`: the project's folder, its checkout root, in the form of the home path.
- `github`: the project's GitHub repo as `owner/repo`, GitHub's own answer from `gh repo view`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.

Other tools add keys of their own as more lines in the same block; this skill reads only its three, so a page with extra keys is in step while those three are.
A page is **readable** when it follows this format, which `scripts/lib.sh`'s `parse_page` checks.
The **page name** is the repo part of the `owner/repo` the project's `origin` names.

`scripts/registry.sh` makes every read, preview and write of this section.

**Read**, in calls of this section's own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" pages
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --check
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --check
```

`pages` classes each page as `readable:` or `unreadable:`, marks the **home's page**, the readable page whose `path` names the root, and gives GitHub's answer for each readable one.

**Propose**, in two parts, each with its own summary row, proposed and confirmed on its own, so the user can take one without the other:

- **Page**: when `page --check` prints `missing:`, the home's page from [seeds/project-page.md](seeds/project-page.md), with its placeholders filled from the home's facts, which `page --print` prints in full.
  It is in step when `page --check` prints `in step:`.
- **README link**: every page's link in the README's `## Pages` list, the page the **Page** part proposes included.
  `readme --print` prints the README as the write would leave it: with no README, the new file from [seeds/registry-readme.md](seeds/registry-readme.md), shown in full; otherwise shown as its diff, `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --print | diff -u projects/README.md -`.
  It is in step when `readme --check` prints `in step`, or only `no page:` lines.

Each of these is a finding, with no write proposed, listed in the end report under **Left for you**; the summary names it in the row of the part it concerns, a `no page:` link in **README link**'s and the rest in **Page**'s:

- an `unreadable:` page, naming what is wrong with it;
- a readable page that `differs from GitHub`, naming the key and GitHub's answer, or one whose repo `gh repo view` can't reach;
- a **taken page name**: `page --check` prints `taken:`, a page of that name that names another folder; the user renames one of the two projects;
- a `no page:` link, to a page that doesn't exist.

An existing page is never rewritten, whatever its state: the page is the user's once written.
The section is in step when both parts are and it has no finding.

**Write** each confirmed part, the page first:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme
```

`readme` links only the pages that exist, so a declined page gets no link.

Done when the README exists, a readable page names the root and every page has its link, or the user declined what is missing, and every finding is recorded for the end report.

### Settings

`.claude/settings.json` holds two parts of this skill's, **Folder access** and the **git stash deny rule**, each proposed and confirmed on its own.
`scripts/settings.sh` makes every read and edit of the file, with `python3`.
First read the file's shape:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" shape
```

- `absent` or `ok`: go on to the parts.
  An absent `permissions`, `deny` or `additionalDirectories` is no finding: the part that needs it adds it.
- `finding:` and what is wrong, such as a file that is not a JSON object: a finding of the section; propose no edit for either part, and list it under **Left for you** with the fix by hand.

Each part's read prints `ok` when the part is in step, or one line per entry that is missing or extra.
An edit run with `--print` before its command writes the edited file to stdout and leaves the file alone, so the proposal is that output's diff against the file, such as `sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" --print add-deny <entry>... | diff -u .claude/settings.json -`, or, with the file absent, the new file's whole content.
An edit changes only its part's entries, keeping every other key and entry in order, and writes the whole file back as JSON, one entry per line, so a hand-formatted file comes out reformatted; the `--print` diff shows that before the user confirms.
With both parts confirmed, write them in the order below, the second editing the file the first left.

#### Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each `readable:` line of `registry.sh pages` except the home's page, and of a page this run proposes.
On a new home, or one whose only page is its own, that set is empty.

Pass each registered folder as its page's `path`, quoted so the shell keeps its `~`, or none when the set is empty:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" dirs "<path>" ...
```

Folders compare with a leading `~` expanded and a trailing `/` dropped, so an entry naming a registered folder in another form matches and stays as it is.

- `missing: <folder>`: propose appending it, written as its page's `path` is.
- `extra: <entry>`: an entry naming no registered folder, the home's root included.
  Propose removing each as its own option, since the user may have added it on purpose and keep it.
  The question tool takes at most four options, so a question holds up to three removals beside a **Keep them** option; with more than three `extra:` entries, ask the rest in further questions of the same batch.

The edits, one value per folder or entry the user confirmed:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" add-dir "<path>"
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" remove-dir "<entry>"
```

`remove-dir` takes the entry exactly as the read printed it.

Done when the list holds every registered folder and nothing else, or the user declined what differs, or the file's shape is a finding.

#### git stash deny rule

Every worktree of a repo shares one stash, so a bare `git stash pop` in one session can take another session's work.
The rule is two entries in `permissions.deny`, each that exact string: `"Bash(git stash*)"` and `"Bash(git -C * stash*)"`.
This read prints `missing: <entry>` for each one absent:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" deny 'Bash(git stash*)' 'Bash(git -C * stash*)'
```

Propose appending each missing entry after the entries already there.
The edit is the same command with `add-deny` in place of `deny`, passing every missing entry in that one call.

Done when `permissions.deny` holds both entries, or the user declined the part, or the file's shape is a finding.

### `.gitignore`

Agent worktrees live in `.claude/worktrees/`, and ignoring that folder keeps them out of `git status`.
A line ignores it when, its whitespace and its leading and trailing `/` stripped, it is `.claude/worktrees`.
The proposal appends `.claude/worktrees/` on its own line, or creates `.gitignore` holding it.

`scripts/gitignore.sh` reads, previews and writes it: `--check` prints `in step` or `missing`, and the proposal is `sh "${CLAUDE_SKILL_DIR}/scripts/gitignore.sh" --print | diff -u .gitignore -`, or that output alone as the new file when `.gitignore` is absent.
After confirmation, write it:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/gitignore.sh"
```

Done when `.gitignore` holds a line that ignores `.claude/worktrees`, or the user declined the section.

### Workflow labels

The home's repo, and each registered project's, holds every workflow label, as its seed has it, and the home's `docs/agents/workflow-labels.md` lists them with the role each marks.
The label set's seed is [seeds/workflow-labels.json](seeds/workflow-labels.json): the triage roles, `idea`, `spec` and the `wayfinder:*` labels, each with its colour and description; `wontfix` is in it with GitHub's default colour and description, so a repo created without GitHub's default labels gets it too.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).

**Tracker gate.** The home's parts run only when the tracker is **GitHub Issues**.
On any other tracker they are **skipped**: they run none of their reads or writes, and the summary marks both **skipped**, because the tracker is not GitHub Issues.

Two parts for the home, each proposed and confirmed on its own: the **labels** and the **doc**; then one **project labels** part per registered project, below.

**Triage names.** `/setup-matt-pocock-skills` lets a home rename its triage labels, so the five triage-role labels in the seed take the home's names from `docs/agents/triage-labels.md`, when it exists; colours and descriptions always come from the seed.
The **label set** is the seed with these names applied.

`scripts/labels.sh` makes every read, preview and write of this section, with `python3`; it reads the seeds, `triage-labels.md` and the repo's labels itself, names matching ignoring letter case and colours compared lowercased.
When `gh` fails, it prints `labels.sh:` and gh's message and exits 1: record that as a finding of the part.

**Read the labels**, in a call of this section's own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --check
```

It prints `missing: <name>` for each label the repo lacks, the **missing set**, then `differs: <name>` for each whose colour or description is not the seed's, the **differing set**, or `ok` when the part is in step.
The summary's Notes count each set, such as "7 missing, 4 differ".

**Propose the labels** in one question, never one per label, whose preview is this command's output as it prints it, a table of each create and update with the current and seed values, then each command as it will run:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --print
```

The question's wording names each half it holds:

- only creates: "Create these N labels?", with the options **Yes** (recommended) and **No**;
- only updates: "Update these N labels to the seed's colour and description?", with **Yes** (recommended) and **No**;
- both: "Create these N labels, and update these M to the seed's colour and description?", with **Create and update** (recommended), **Create only** and **Neither**, so the update stays its own yes or no.

Labels are shared by the whole repo, so the table shows exactly what each update replaces.
On a declined update, the end report notes it once under **Left for you**, as one line naming the labels left as they are.

**Read the doc.** Its **draft** is the doc seed with the home's triage names, its table padded again to fit; this prints `absent`, `in step` or `differs`, comparing the file with the draft byte for byte:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --check
```

**Propose the doc** in its own question, whose preview is `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --print`, the new file when absent, or that output piped to `diff -u docs/agents/workflow-labels.md -` when it differs.

**Write the labels** after confirmation, with no flag for **Yes** or **Create and update**, or with `--create-only` for **Create only**:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh"
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --create-only
```

It creates the missing set without `--force`, so an existing label changes only through a confirmed update, and verifies every label with one more `gh label list`, ending on `verified: <n> of <m> labels`: the write succeeded when the two numbers are equal.
Record each `failed:` and `not verified:` line as a failed command for the end report.

**Write the doc** after confirmation: `--doc` when the read printed `absent`, and `--doc --replace` when it printed `differs`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --replace
```

**Project labels.** Each `readable:` page of `registry.sh pages` but the home's is a part, its row's Part `Labels: <page name>`, with the page's `path` as `<folder>` and `github` as `<github>`.
Its gate is the project's own tracker, `sh "${CLAUDE_SKILL_DIR}/scripts/tracker.sh" "<folder>"`: on `other` or `no folder` the part is **skipped**, its Notes saying the project's tracker is not GitHub Issues or its folder is missing.
Otherwise it is the home's labels part run against the project: add `--project "<folder>" -R <github>` to each labels call above but the `--doc` ones, such as `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --check --project "<folder>" -R <github>`, which takes the triage names from the project's own `docs/agents/triage-labels.md` and reads and writes that repo's labels.
Ask one question per project, worded as the home's with `<github>` named, and write and verify it as the home's.
It writes no file, so the project's repo files are never touched.

Done when the home's parts are skipped on a tracker other than GitHub Issues, or when every label in the label set exists in the repo, each differing label is updated or its update declined, as the script's verifying list shows, and `docs/agents/workflow-labels.md` equals its draft or its part was declined; and each project labels part is skipped, or holds the label set likewise.

### Home rules

The home rules are a `## Home` section, from [seeds/home-rules.md](seeds/home-rules.md), telling an agent in the home where it is, which project a request targets, and where that project's facts live.
The section is this skill's, kept equal to the seed, so the seed's opening line tells the user a home's own rules go in a section of their own.

Two parts, each with its own summary row, proposed and confirmed on its own: the **`## Home` section** and the **CLAUDE.md import**.

**Read**, in calls of this section's own.
First the layout, one line per file: `<file>: absent`, or `<file>: present`, followed by `, holds ## Home` when it has a `## Home` line and, for `CLAUDE.md`, `, only imports AGENTS.md` when it does; a flag left out does not hold:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/rules-layout.sh"
```

From it, pick the section's file as **`## Home` section** says, then run both parts' checks, `home-rules.sh --check <file>` and `claude-import.sh --check`; when both files hold their own content, run `home-rules.sh --check` on each, which settles the file or shows each one's state in the question.
When both parts print `in step`, the read is done.
Otherwise, or when the file is the user's to choose, read each present file whole from disk with `cat`, and the seed, so the question can show them.

#### `## Home` section

**The file.** One file at the root holds the section; this part never creates the other:

- Only `AGENTS.md`, or only `CLAUDE.md`: that file.
- Both, and `CLAUDE.md` only imports `AGENTS.md`: `AGENTS.md`.
- Both, each with its own content, and exactly one holds a `## Home` section that `home-rules.sh --check` prints `in step` for: that one, so a rerun after the section's write asks nothing.
- Both, each with its own content, otherwise: ask the user which file, leading with the one holding a `## Home` line when exactly one does, and otherwise the one holding the `## Agent skills` block; the summary row says the file is the user's to choose.

**The section** runs from its `## Home` line to the line before the next `## ` heading, or to the file's end, its trailing blank lines aside.
This prints its state, `absent`, `in step` or `differs`, so the comparison with the seed is the script's:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" --check <AGENTS.md or CLAUDE.md>
```

- `absent`: propose the seed as a new section just before the `## Agent skills` line, or at the file's end when it has none.
- `differs`: propose the seed in its place; a user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

Either proposal's diff is `sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" --print <file> | diff -u <file> -`.
After confirmation, the write splices the seed in as it is, keeping every other line of the file; pass it the chosen file:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" <AGENTS.md or CLAUDE.md>
```

#### CLAUDE.md import

Claude Code loads `CLAUDE.md` and never `AGENTS.md` on its own, so in a home with `AGENTS.md` a Claude session gets the home rules and the `## Agent skills` block only when `CLAUDE.md` imports `AGENTS.md`, with a line `@AGENTS.md`.
The part is in step when `AGENTS.md` is absent or the import is there.
Otherwise propose it:

- `AGENTS.md` and no `CLAUDE.md`: create `CLAUDE.md` holding the one line `@AGENTS.md`, shown as the new file.
- Both, with no import in `CLAUDE.md`: add `@AGENTS.md` and one blank line above its content, shown as the diff.

`scripts/claude-import.sh` reads, previews and writes it: `--check` prints `in step` or `missing`, and the proposal is `sh "${CLAUDE_SKILL_DIR}/scripts/claude-import.sh" --print | diff -u CLAUDE.md -`, or that output alone as the new file when `CLAUDE.md` is absent.
After confirmation, write it:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/claude-import.sh"
```

Done when the `## Home` section equals the seed and the import is in place or not needed, or the user declined what differs.

## End report

Close every run with one report.
A run that ends early reports only why: the prerequisites' list of fixes when they stopped the run, the refusal when the home is nested, and the reason when add mode refused or stopped.
Otherwise the report holds the parts below, in this order; leave out a part with nothing in it, except **Written**, which says "Nothing written" on a run that wrote nothing.

- **Written**: each file created or changed and each command run, such as a `gh label create`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, one line for all of them; in add mode, the project's parts that were already in step.
  The prerequisites are a gate, not a section, so they have no entry.
  A skipped **Workflow labels** part goes here too, the home's or a project's, saying why it was skipped.
- **Left for you**: each part the user declined, and each finding no section fixed, with the action that fixes it: the page to repair and what is wrong with it, the page key to set to GitHub's answer, the page name to settle by renaming one of two projects, the link with no page to remove, the settings file to fix by hand, each file a write left as `changed since read` for the user to settle, the labels whose update was declined, in one line, and each `gh label` command that failed, with gh's message.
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
