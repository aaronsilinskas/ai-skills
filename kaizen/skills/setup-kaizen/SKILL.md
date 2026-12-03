---
name: setup-kaizen
description: Layer kaizen onto a /setup-home home, or audit one; run after /setup-home.
disable-model-invocation: true
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*) Bash(kaizen project leak-check*)
---

# Setup kaizen

Make a home that `/setup-home` made a kaizen **home**, or keep an existing kaizen home in step.
The terms (**home**, **project**, **project registry**, **home marker**, **hook entry**, **home overlay**, **leak check**) are kaizen's, as its glossary defines them.

Explore, send the summary, ask, confirm, then write: nothing is written, and no command that changes the home or its repo runs, before the user confirms it.

**Reruns.** Each section's in-step test is the state its own write leaves, and each write is skipped when the home already holds it.
So a rerun straight after a full run reports every section **in step**, proposes nothing and ends with an empty **Written** list.
A rerun after a partial run, stopped partway or with parts declined, proposes only what is left: a run stopped before the marker write is still a new home, and one stopped after it is an audit, which runs the same sections.

`/setup-home` owns what any home needs: the project registry and its pages' `path`, `github` and `public`, folder access, the `git stash` deny rule, the worktrees line in `.gitignore`, the workflow labels with `docs/agents/workflow-labels.md`, and the `## Home` rules.
This skill writes none of them; when the home lacks what `setup-home` writes, tell the user to run `/setup-home`, then run this skill again.

**Scripts.** The seed files this skill writes from are in [seeds/](seeds/), and its scripts in [scripts/](scripts/).
Both are in this skill's folder, `${CLAUDE_SKILL_DIR}`.
The files this one points you to name that folder unexpanded, as the `CLAUDE_SKILL_DIR` variable: use this folder's path there; where it is unexpanded here too, outside Claude Code, it is the folder holding this `SKILL.md`.
Run each script from the home's root as `sh "${CLAUDE_SKILL_DIR}/scripts/<script>.sh"`, with its inputs as arguments, so it runs the same from zsh or bash.
Type that full path in every call, never a relative one or one held in a shell variable: only the full path is pre-approved, so any other form asks the user for permission.
Every other command this skill names runs from the home's root too.
They share `scripts/lib.sh`, which each sources from its own folder; never run it on its own.
Read and write each file only through the script its section names: the script's output is the file's state and its draft, and each script's header lists what it prints.
Several scripts exit non-zero by design, to report a state such as `missing`, and `diff -u` does when it shows a diff, so a tool call that ends in one reports an error even when it worked: read its output for the result.

## Process

### 1. Choose the path

A repo with no `kaizen.toml` at its root is a **new home**; one with a `kaizen.toml` there is an existing home, and the run is an **audit**.
Both paths run the same sections, and each section proposes only what the home lacks.

First refuse a home that would not stand apart from another: one inside another home, or one whose `KAIZEN_HOME` names another root.

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/stand-apart.sh"
```

It prints `path: new home` or `path: audit`, or a `refused:` and a `fix:` line per refusal.
On a refusal, tell the user which check refused and its fix, then stop, writing nothing.
Homes never reference each other (ADR 0002), so name neither the other home nor its path, here or anywhere in the run.

Done when neither check refused, and you know whether the run is a new home or an audit.

### 2. Explore

Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Then explore one section at a time, in the order **Sections** lists them: run each section's `check`, each in a call of its own, then its `print` or `diff` for the draft.

Done when every row of the step 3 template has a state, and every **missing** or **differs** row has its full draft in hand.

### 3. Send the summary

The **summary** is a gate: the asking step begins only after it has gone out.
Send it as a message of its own, in a turn that asks nothing: no question in its text and no question tool call beside it.
It is the user's map of the whole home, so send it on every run: a new home, an audit, and a rerun where every row is in step.
When no row is **missing** or **differs**, nothing is proposed: follow the summary with the end report in the same turn, since steps 4 to 6 have nothing to ask or write.

Fill in this template: the tracker line, then one row per section and part under **Sections**, in their order, the **Prerequisites** aside.

```markdown
Tracker: GitHub Issues on `<owner>/<repo>`; <new home | audit>

| Section | Part | State | What |
| --- | --- | --- | --- |
| Home marker and settings | `KAIZEN_HOME` | <state> | <a few words> |
| Home marker and settings | Home marker | <state> | <a few words> |
| Hook entries | | <state> | <a few words> |
| Doc pointers and overlay | Issue-tracker doc | <state> | <a few words> |
| Doc pointers and overlay | Home overlay | <state> | <a few words> |
| Doc pointers and overlay | `## Agent skills` pointers | <state> | <a few words> |
| Registry keys | `<page>` | <state> | <a few words> |
| Leak check | | <state> | <a few words> |
```

Each row's state is one of:

- **in step**: nothing to change, so the run asks nothing about it;
- **missing**: the home lacks it, and the **What** column names what;
- **differs**: the home holds it in another form, and **What** names how;
- **skipped**: the run will not propose it, and **What** says why, such as the **Leak check** before the marker exists ("runs after the writes");
- **finding**: something no write of this skill fixes, such as a settings file that is not a JSON object, or a leak check refusal.

**Registry keys** has one row per page.
`<page>`, here and in that section's commands, is the page's name: its file name in `projects/` without `.md`, such as `ai-skills` for `projects/ai-skills.md`.

Done when the filled template has gone out in a message of its own, and no question has been asked yet.

### 4. Ask, section by section

Begin only after the summary message has gone out.

A **part** is one row of the summary: a section's named part, a registry page, or a section that has no parts.
Each part is proposed and confirmed on its own, with one question per part not in step, taken in the summary's order.
One call to the question tool carries up to four questions.
A question that depends on an earlier answer waits for the next call: when both `AGENTS.md` and `CLAUDE.md` hold the `## Agent skills` block, ask which file to write first, and ask the pointers' draft in the next call.
The **Leak check** runs without a question; only a finding of its run is put to the user, as that section says.

- Lead each question with the recommended answer, so the user can accept it in a word.
- Show the **draft** in the question, in full: each file's proposed content, or for a file that exists, its diff, and each command the section would run, written out with its values filled in, such as `pre-commit install`.
  The user confirms only what they have read, so a one-line description of a file or a command is a summary, not a draft.
  Put the draft in the recommended option's `preview`: Claude Code's `AskUserQuestion` shows it as monospace Markdown.
  When the question tool has no preview, send the draft in a message just before the question.

Done when every part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft before it is written.
Collect every answer first: write nothing, and run no command that changes the home or its repo, until every presented part is confirmed or declined.
A part the user declines stays as it is, and the end report lists it as left for them.

Done when every presented part is confirmed, as drafted or as the user edited it, or declined.

### 6. Write

Write what each confirmed part proposed, and run its commands, in the order **Sections** lists them, through each section's `write`.
The order matters: the home marker exists before the leak check runs.

The **Leak check** runs last, unasked, when any section wrote, and is the one section with a second round: once it has run, put each finding to the user, confirm, and write, as that section says.

Done when every confirmed part is written or skipped as already held, each of its commands has run or failed with its message recorded for the end report, the leak check has run, and each leak finding has been put to the user and answered.

### 7. Report

Close with the **End report** section.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.

### Prerequisites

Check every prerequisite before any other section, then report all the missing ones together.
The check tests presence only, never a version, so an upstream update or the install layout never fails it.

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/prerequisites.sh"
```

It prints a line per missing prerequisite, and two lines the later sections read, so take each from here rather than reading it again:

- `github: <owner>/<repo>`: the home's **GitHub repo**, which the later sections fill in.
- `home page: projects/<page>.md, public: <true|false>`: the home's own page.

| Prerequisite | Fix when missing |
| --- | --- |
| `kaizen` on the PATH | `uv tool install kaizen-kit` |
| A home `/setup-home` made: the home's own page, the `## Home` section | Install `setup-home` with the general install of `aaronsilinskas/ai-skills`, `npx skills add aaronsilinskas/ai-skills`, then run `/setup-home`; it checks Matt Pocock's skills and the engineering skills itself |
| The issue-tracker doc | The user runs `/setup-matt-pocock-skills` |
| A GitHub `origin` | Add or fix the `origin` remote; when `gh` can't reach it, `gh auth login` with an account that can read the repo |
| Each skill set on the seed list | The whole set's install from the seed list |

A `stop:` line names a tracker other than GitHub Issues.
This skill sets up GitHub Issues homes only, so tell the user that one-line reason, run no other section, write nothing, and end the run there.

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): one row per skill set the home needs, with its marker skill and how to install the whole set; the user grows it by adding rows.
A `missing skill set:` line names a set whose marker skill the folder check didn't find; drop each one whose marker the session already lists among its skills, as `<skill>` or `<plugin>:<skill>`.
A set is a whole: offer only the whole set's install, never one of its skills on its own.

This skill installs no skill: how a home installs its skills is the home's choice, so report each missing set with a command the user runs, or adapt it to the home's own method.

When anything is missing, list every missing prerequisite in one message, one row per distinct fix:

- what `/setup-home` has yet to write is one row, naming the home's page or the `## Home` section or both, with the install and the `/setup-home` run in code blocks the user can copy;
- each missing skill set is its own row, with its name and its install from the seed list, a command in a code block the user can copy.

Close with an ask that names each fix, such as "Install `kaizen-workflows`, then run `/setup-home`".
Then stop: run no other section, write nothing, and tell the user to run this skill again once the fixes are in.

Done when nothing is missing, or the user has the full list of what is missing and its fixes and the run has stopped.

### Home marker and settings

Two parts: the `KAIZEN_HOME` entry, and the home marker, a new one on a new home or its stale keys removed on an audit.

The **home path** is the root as a home writes it into its own files: `~/<path from your user directory>` when the root is under `$HOME`, so it holds no user name, and absolute otherwise.
The scripts that write it work it out themselves.

#### `KAIZEN_HOME`

`.claude/settings.json` holds one entry of this skill's, `env.KAIZEN_HOME` set to the home path, so sessions started in the home find it.
Its other entries are `setup-home`'s or the user's, and `write` keeps every other byte.

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/kaizen-home.sh" check
sh "${CLAUDE_SKILL_DIR}/scripts/kaizen-home.sh" diff
sh "${CLAUDE_SKILL_DIR}/scripts/kaizen-home.sh" write
```

Propose only what is missing or wrong, from the state `check` prints:

- `missing: ...`: add the entry.
- `differs: the home's root in another form`, such as absolute: the home path in its place.
- `differs: another root`: the home path in its place.
  The old value may be another home's root, so show the entry only through `kaizen-home.sh diff`, which prints it as `<another root>`.
- `in step`: nothing to change.

`diff` prints the draft: the file's diff, or its whole content when the file is absent.
A `finding:` line, for a file that is not a JSON object or whose `env` is not an object, proposes no edit: say which, and list it in the end report as left for the user.

Done when the file holds the entry, or the user declined it, or its finding is recorded for the end report.

#### Home marker

On a new home, propose `kaizen.toml` at the root from [seeds/home-marker.toml](seeds/home-marker.toml), filled with the home's GitHub repo and the home path, `allow` left empty:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" check <owner>/<repo>
sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" print <owner>/<repo>
sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" write <owner>/<repo>
```

`check` prints `missing` while `kaizen.toml` is absent, and `print` prints the filled file, the draft.

A marker that exists is the home's, whatever it holds, but for its **stale keys**, the ones kaizen no longer reads, each named on a `stale: <key>` line of `check`; the part's state is then **differs**.
Propose removing them, with the diff `sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" print <owner>/<repo> | diff -u kaizen.toml -` shows.

The marker's `own` list holds the home's repo and path, which a public home's leak check then refuses wherever the home's files hold them, the marker and the home's page included.
When the `home page:` line ends `public: true`, say so beside the marker, and let the user decide whether to make the repo private before the **Leak check** section runs.

Write the marker after the `KAIZEN_HOME` write, so a run stopped partway leaves no marker and a rerun still takes the new-home path.
The leak check parses the marker first, so its refusal naming `kaizen.toml` is a finding of this part.

Done when the marker exists with no stale key and the leak check shows no refusal naming `kaizen.toml`, or the user declined the marker or the stale keys' removal.

### Hook entries

The home's `.pre-commit-config.yaml` runs every kaizen **hook entry**, from [seeds/hook-entries.yaml](seeds/hook-entries.yaml), and its git hook is installed.
For what each hook does, point the user to `kaizen hook --help` and `kaizen hook <command> --help`; the home gets no hook doc.

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/hook-entries.sh" check
sh "${CLAUDE_SKILL_DIR}/scripts/hook-entries.sh" print
sh "${CLAUDE_SKILL_DIR}/scripts/hook-entries.sh" print | diff -u .pre-commit-config.yaml -
sh "${CLAUDE_SKILL_DIR}/scripts/hook-entries.sh" write
```

Show the draft with the second command, `print` alone, when `check` printed `absent:`, and with the third, the diff, otherwise: `diff` exits 2 on an absent config.

**Propose.**

- `ok`: the config holds every seed entry, so the config needs nothing; the `pre-commit:` and `git hook:` lines below still apply.
- `absent: .pre-commit-config.yaml`: the whole seed as the config; show the `print` output alone, which is the whole file.
- `missing:` lines: one new `repo: local` item holding only the missing entries, appended to `repos:`; show the diff the third command prints.
  The user's own items and hooks, and every kaizen entry already there, stay as they are, even one whose fields differ from the seed.
- A `finding:` line, for a `repos:` that is no block list, proposes no write: list it in the end report as left for the user.
- `git hook: not installed`: run `pre-commit install`, after the config write, and only in the home's main checkout.
  Every worktree shares one git hook, so an install from a linked worktree breaks every commit once that worktree is gone.
  When the line ends `, from the main checkout <dir>`, leave the install to the user, naming that checkout as the place to run it.
  When `check` prints `pre-commit: does not run`, propose no command: tell the user to install `pre-commit` (for example `uv tool install pre-commit`), then run `pre-commit install` in the home's main checkout.
  A refusal from `pre-commit install`, such as one over `core.hooksPath`, is reported as the tool printed it, for the user to settle.

Done when the config holds every seed entry and the git hook is installed, or the user declined what is missing, or the install is listed in the end report for the user to run.

### Doc pointers and overlay

Three parts: the issue-tracker doc, the starter home overlay and the `## Agent skills` pointers.
They point the home's agent docs at the `kaizen-workflows` skill, which carries the workflow rules, so this section writes no workflow doc into `docs/agents/`: no `workflows.md`, `implement.md`, `implement-spec.md`, `issue-conventions.md` or `pre-commit-hooks.md`.
Leave `triage-labels.md` and `domain.md` as they are: neither restates a rule `kaizen-workflows` gives.

#### Issue-tracker doc

`/setup-matt-pocock-skills` seeds `docs/agents/issue-tracker.md`, but the file is the home's, and this part writes it whole from [seeds/issue-tracker.md](seeds/issue-tracker.md), which sends every issue operation to `kaizen-workflows`' issue conventions.
The one thing a home keeps from its file is its **PR flag**, the "PRs as a request surface" flag that `/triage` reads, such as `yes` or `no`; every other line comes from the seed, so a fix to the seed reaches every home on its next run.
`issue-tracker.sh` fills the seed with the flag, read through `pr-flag.sh`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/issue-tracker.sh" check docs/agents/issue-tracker.md
sh "${CLAUDE_SKILL_DIR}/scripts/issue-tracker.sh" print docs/agents/issue-tracker.md | diff -u docs/agents/issue-tracker.md -
sh "${CLAUDE_SKILL_DIR}/scripts/issue-tracker.sh" write docs/agents/issue-tracker.md
```

When `check` prints `differs` or `missing`, propose the draft as the whole file: its diff, or for a `missing` file the `print` output alone.
The rewrite touches most of the file, and the user confirms only the lines they have read, so show every line of the diff, however long.
A rerun of `/setup-matt-pocock-skills` brings back its own version, and the next run proposes the draft again.

When the user edited the draft, save it as they edited it to a file outside the home, such as one in your scratch folder, and pass that file to `write` as a second argument:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/issue-tracker.sh" write docs/agents/issue-tracker.md <edited draft>
```

Done when the doc equals its draft, or the user declined it.

#### Home overlay

`docs/agents/home-overlay.md` is the home's own file: when it exists it is in step, its rules the home's.
When it is absent, propose [seeds/home-overlay.md](seeds/home-overlay.md), which `print` shows in full:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/seed-copy.sh" check home-overlay.md docs/agents/home-overlay.md
sh "${CLAUDE_SKILL_DIR}/scripts/seed-copy.sh" print home-overlay.md docs/agents/home-overlay.md
sh "${CLAUDE_SKILL_DIR}/scripts/seed-copy.sh" write home-overlay.md docs/agents/home-overlay.md
```

Done when `check` prints `present`, or the user declined the overlay.

#### `## Agent skills` pointers

Two pointers, both in whichever of `AGENTS.md` or `CLAUDE.md` at the root holds the `## Agent skills` block:

- the `### kaizen workflows` subsection, from [seeds/agent-skills-pointers.md](seeds/agent-skills-pointers.md);
- the `### Issue tracker` subsection `/setup-matt-pocock-skills` wrote, whose line sends issues through the `gh` CLI; [seeds/issue-tracker-pointer.md](seeds/issue-tracker-pointer.md) points it at `kaizen issue` and the issue conventions instead.

Find the file first:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/pointers.sh" find
```

It prints `block: <file>` for each file that holds the block, or `block: none`.
When both files hold it, ask the user which to write, as step 4 says.
Write only a file that holds the block.

Then check, print and write both pointers, naming that file (`AGENTS.md` here) and the home's GitHub repo:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/pointers.sh" check AGENTS.md <owner>/<repo>
sh "${CLAUDE_SKILL_DIR}/scripts/pointers.sh" print AGENTS.md <owner>/<repo> | diff -u AGENTS.md -
sh "${CLAUDE_SKILL_DIR}/scripts/pointers.sh" write AGENTS.md <owner>/<repo>
```

`check` prints one line per pointer.
A `### kaizen workflows: missing` draft appends the subsection as the block's last; a `differs` one, for either pointer, replaces the subsection, since this skill owns both.
`### Issue tracker: absent, nothing to change` means `docs/agents/issue-tracker.md` carries the issue rules.
The second command shows both pointers' edits as one diff of the file.

When the user edited the draft, save the whole file as `print` printed it, with their edits, to a file outside the home, and pass that file to `write` as a third argument:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/pointers.sh" write AGENTS.md <owner>/<repo> <edited draft>
```

Done when `check` prints `in step` or `absent, nothing to change` for each pointer, or the user declined what is missing.

### Registry keys

`setup-home` writes each page in the home's project registry, `projects/`, with three keys: `path`, `github` and `public`.
kaizen reads two more from the same frontmatter block, and this section adds whichever of them a page lacks:

- `check`: the project's check command, or `none` when it has nothing to run.
- `code_paths`: the paths a docs change may not touch, comma-separated.
  A page with no `code_paths` key makes `kaizen ticket start` and `kaizen ticket ship` refuse every docs change, and kaizen refuses an empty `code_paths:`, so a project with no code declares `code_paths: ,`, a list with no entries.

A key a page already has stays as it is, whatever its value: `path`, `github` and `public` are `setup-home`'s, and a `check` or `code_paths` the page holds is the user's.
This section registers no project; registering one is `/setup-home add <path>`.

**Read.** List the pages, every `projects/*.md` but `README.md`, then check each one in a call of its own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry-keys.sh" pages
sh "${CLAUDE_SKILL_DIR}/scripts/registry-keys.sh" check projects/<page>.md
```

It reads the page's checkout, its `path`, and writes nothing there.
It prints `in step`, or each key's state followed by the `candidate:`, `kept:` and `dropped:` lines the script picked from the checkout and the `draft:` lines this section proposes; its header lists the rules it picks them by.
When a line looks wrong against those rules, such as a candidate that is no check, say so beside the draft and recommend the draft without it.
A `finding:` line proposes no write and names its fix: a page with no frontmatter or no `path` is the user's to settle with `/setup-home`, and a `path` that is no checkout's root means the folder moved or isn't cloned here.

**Propose.** Each page lacking a key is a part, the home's page first, then the others in name order, with the page's diff as its draft:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry-keys.sh" print projects/<page>.md | diff -u projects/<page>.md -
```

Recommend a `check` draft naming where it was found, and name the directories kept and dropped beside the `code_paths` draft, so the user confirms the code paths or edits them.
With several candidates, which one is the check command is the user's call, so the draft leaves `check` out.
The page's `check` is then a **finding**: its summary row's state is **finding**, naming the candidates, or **missing** when the page lacks `code_paths` too.
When its part is asked, list the candidates beside the draft, so the user can add one to it; otherwise ask nothing about them.

**Write.** Run `write`.
When the user edited the draft, or added a candidate, pass the confirmed lines as arguments, each one whole, to `write`, and the same lines to `print` to show their diff:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry-keys.sh" write projects/<page>.md "check: npm test" "code_paths: src/, scripts/"
```

The script leaves out a line whose key the page already sets, and refuses a value kaizen would refuse.
A page's `check`, when it has several candidates and the user added none, stays unset: the end report lists it under **Left for you**, with the candidates.

Done when every readable page sets `code_paths`, and sets `check` or has its several candidates recorded for the end report, or the user declined what is missing, and every finding is recorded for the end report.

### Leak check

The **leak check** refuses text in the home's files that points outside the home: a local path or a repo of the home's owners that the home neither registers nor allows, and in a public project, the home's own repo and path.
Its fixes edit what the other sections wrote, so it runs after their writes; while exploring, run it only when the marker already exists.
On a run that writes nothing, that run while exploring is its only one.
Run it without asking: the user is asked only about a finding.
A run that finds nothing puts the section **in step**, in the summary and in the end report.

**Before each run.** The check searches tracked files only, so before every run of it, the one while exploring included, first mark every untracked setup file **intent-to-add**, so every file the commit will name is searched.
This changes no file's content, only records paths in the index, so it needs no confirmation:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/intent-to-add.sh"
```

It marks each untracked setup file, the ones the end report would list as `(untracked)`: each file a `write` created, each one it edited that `/setup-home` left uncommitted, and each `/setup-home` file this run didn't touch, such as `projects/README.md`.
Every `write` lands in a setup file; name a file outside them as an argument, and the script marks it too.
Intent-to-add records only the path, so the check reads the file from the working tree while a plain `git commit` still takes nothing from it until the user stages it.

**Read.** Run `kaizen project leak-check 2>&1`.

- `leak check found nothing in ...`: in step.
- A refusal starting `refused: leak check:`: each finding is an indented line `<file>:<line>: <rule> <match> (fix: ...)`, and the indented `fix:` line after them is the refusal's own fix, not a finding.
- A refusal starting `refused: home: <root>/kaizen.toml`: the marker is not well formed, a finding of **Home marker and settings**; put it to the user with the fix the refusal names.
- Any other refusal, such as a registry page kaizen can't parse: show it with the fix it names, propose no write, and list it in the end report as left for the user.

**Propose.** On a `refused: leak check:` finding, read [LEAK-FIXES.md](LEAK-FIXES.md) before you choose a fix: it holds the fixes, when each fits, and the scripts that draft them.
Put each finding to the user in plain words, one question per finding: what the text is, the file and line it sits on, why it points outside the home, and the fix you recommend, first, with the alternatives beside it.

**Write.** After confirmation, run each fix's `write`, then run `kaizen project leak-check` again and put any finding left to the user the same way.
A finding the user will register is listed in the end report with its `/setup-home add <path>` run.

Done when the leak check finds nothing, or each finding left has a fix the user declined or will run, and is listed in the end report.

### End report

Close every run with one report, also when the **Prerequisites** check stopped it (then it is that check's list of fixes).
After the leak check, read the report's git lists with one script:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/end-report.sh"
```

A **setup file** is one this skill, `/setup-home` or `/setup-matt-pocock-skills` writes: `kaizen.toml`, `.pre-commit-config.yaml`, `.claude/settings.json`, `.gitignore`, `AGENTS.md`, `CLAUDE.md`, or a file under `docs/agents/` or `projects/`.
The script reports a setup file that is modified or untracked as `pending:`, so the commit takes the whole setup, and leaves every other untracked file out of it.

- **Written**: each file created or changed, and each command run, such as `pre-commit install`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, one line for all of them; the **Prerequisites** check is a gate, not a section, so it has no entry.
- **Left for you**: each part the user declined, and each finding about the home no section fixed, with the action that fixes it: a settings file that can't be edited, `pre-commit install` to run in the main checkout or once `pre-commit` is installed, each page's `check` left unset, with its check candidates, each page **Registry keys** couldn't read or whose `path` is no checkout, a `/setup-home add <path>` run for each project to register, and each leak finding or refusal left.
- **Skill problems**: each fault of this skill met during the run, such as one of its scripts or commands failing or printing a wrong result, or an instruction that didn't fit the home, the ones the run worked around included: the run recovered, but the skill still holds the fault.
  Say what happened and how the run worked around it, and ask the user to report it as an issue on this skill's repo, `aaronsilinskas/ai-skills`.
  They stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR**: whenever a `pending:` line printed, so on a run that wrote nothing too, such as a rerun after a run whose writes were never committed.
  Name a `(intent-to-add)` file that way, the name `git add -N` gives it, here and in every message about it: the index holds its path but none of its content, so `git status` lists it as a new file under the changes not staged for commit.
  An `(untracked)` file is a setup file an earlier run or `/setup-home` wrote and nobody committed; the leak check did not search it.
  A file outside the script's list that a leak fix edited this run is pending too: add it from **Written**.

  Suggest committing them on a branch and merging through a PR, so the change is reviewed, and the `kaizen-leak-check` hook entry checks the new files, the `(untracked)` ones included, at that commit.
  Give one code block the user can copy that runs from the new branch to the open PR, naming every pending file in place of a placeholder, so the commit carries the whole setup.
  For example, after a first run that created three files and edited the settings, `AGENTS.md`, the issue-tracker doc and one page:

  ```sh
  git switch -c setup-kaizen
  git add -- kaizen.toml .pre-commit-config.yaml docs/agents/home-overlay.md .claude/settings.json AGENTS.md docs/agents/issue-tracker.md projects/website.md
  git commit -m "Set up kaizen"
  git push -u origin HEAD
  gh pr create --fill
  ```

  Keep the `git switch` when the `switch:` line says `keep`, and leave it out when it says `leave out`.
  To leave an intent-to-add file out of the commit instead, `git reset -- <file>` unmarks it, leaving it untracked.
- **Not leak-checked**: when the leak check ran, each `not searched:` file, the files it did not search, apart from the skill installs; an `(untracked)` pending file is among them.
  A pass covers only tracked and intent-to-add files, never the whole home, so say they were not searched, and that committing them, or marking them with `git add -N -- <files>` and rerunning this skill, brings them into the check.
- **Skill installs**: on every run the **Prerequisites** check didn't stop, one that wrote nothing included, each `skill install:` path, once, here, so a user who left the choice open hears it again; when the leak check ran, say it was not searched either.
  Say what each choice means, and leave it to the user:
  - committing them vendors the skills into the home, so every clone gets the same copies, each update arrives as a diff reviewed in a PR, and the leak check searches them;
  - leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
- **Restart**: when this run added or changed `env.KAIZEN_HOME`, tell the user to restart the session in the home.
  A session reads its settings once, at its start, so until then `KAIZEN_HOME` keeps its old value in this session, and a `kaizen` command run outside the home's tree finds no home.

Leave out a bullet with no entry, **Written** and **In step** aside.

Done when the report holds every write, every in-step section, every leftover, every pending setup file, every untracked file the leak check skipped, every untracked skill install and every skill problem of this run, and its commands name real files.
