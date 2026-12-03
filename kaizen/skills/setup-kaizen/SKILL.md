---
name: setup-kaizen
description: "Layer kaizen onto a home /setup-home made, or audit a kaizen home: its home marker, KAIZEN_HOME, hook entries, issue-tracker doc, home overlay, agent-doc pointers, registry keys and leak check. Run after /setup-home."
disable-model-invocation: true
---

# Setup kaizen

Make a home that `/setup-home` made a kaizen **home**, or keep an existing kaizen home in step.
The terms (**home marker**, **hook entry**, **home overlay**, **leak check**) are kaizen's, as its glossary defines them; **home**, **project** and **project registry** are `setup-home`'s.

This is a prompt-driven skill, not a script: explore, present what you found, confirm with the user, then write.

**Reruns.** Every write is idempotent: each section's in-step test is the state its own write leaves, and each write is skipped when the home already holds it.
So a rerun straight after a full run reports every section **in step**, proposes nothing and ends with an empty **Written** list.
A rerun after a partial run, stopped partway or with parts declined, proposes only what is left, whichever path it takes: a run stopped before the marker write is still a new home, and one stopped after it is an audit, which runs the same sections.

It builds on the home `/setup-home` made, which is user-invoked.
That skill owns what any home needs: the project registry and its pages' `path`, `github` and `public`, folder access, the `git stash` deny rule, the worktrees line in `.gitignore`, the workflow labels with `docs/agents/workflow-labels.md`, and the `## Home` rules.
This skill writes none of them; when the home lacks what `setup-home` writes, tell the user to run `/setup-home`, then run this skill again.

The seed files this skill writes from are in [seeds/](seeds/).
Its scripts are in [scripts/](scripts/): run each by path from this skill's base directory, the folder that holds this `SKILL.md`, as `sh <base directory>/scripts/<script>.sh`, with its inputs as arguments, so it runs the same from zsh or bash.
They share `scripts/lib.sh`, which each sources from its own folder; never run it on its own.
Some commands exit non-zero by design, to report state rather than a failure: `prerequisites.sh` when anything is missing, `hook-entries.sh check` when an entry is missing or the git hook is not installed, `pointers.sh find` when neither file holds the block, `registry-keys.sh check` and the other scripts' `check` when the file needs a write, and `diff -u` when it shows a diff.
So a tool call that ends in one of them reports an error even when it worked: read its output for the result.

## Process

### 1. Choose the path

A repo with no `kaizen.toml` at its root is a **new home**; one with a `kaizen.toml` there is an existing home, and the run is an **audit**.
Both paths run the same sections, and each section proposes only what the home lacks.

First refuse a home that would not stand apart from another:

- a `kaizen.toml` in a directory above the root, so this repo sits inside another home;
- `KAIZEN_HOME` set to a root other than this one.

Run the check from the root:

```sh
sh <base directory>/scripts/stand-apart.sh
```

When neither check refuses, it prints the path: `path: new home` or `path: audit`.
For each refusal it prints a `refused:` line and a `fix:` line, never the other root's path, and no path line.
On a refusal, tell the user which check refused and its fix, then stop, writing nothing.
Homes never reference each other, so the refusal names neither the other home nor its path.
A stray `KAIZEN_HOME` comes from one of two sources, and the fix names both: another home's settings, when this session started there, or an export in the user's shell profile, which a fresh session inherits again.

Done when neither check refused, and you know whether the run is a new home or an audit.

### 2. Explore

Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Then explore one section at a time, in the order **Sections** lists them: run each section's `check`, in order, each in a call of its own, then its `print` for the draft.
Each script tests a file's presence itself, so an absent file is a state it prints rather than a failed command, and each output stays short enough to read whole.

Done when you know each section's current state and what it would propose.

### 3. Send the summary

The **summary** is a gate: the asking step begins only after it has gone out.
Send it as a message of its own, in a turn that asks nothing: no question in its text and no question tool call beside it.
It is the user's map of the whole home, so send it on every run: a new home, an audit, and a rerun where every row is in step.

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

- **in step**: nothing to change;
- **missing**: the home lacks it, and the **What** column names what;
- **differs**: the home holds it in another form, and **What** names how;
- **skipped**: the run will not propose it, and **What** says why, such as the **Leak check** before the marker exists ("runs after the writes");
- **finding**: something no write of this skill fixes, such as a settings file that is not a JSON object, or a leak check refusal.

**Registry keys** has one row per page.
`<page>`, here and in that section's commands, is the page's name: its file name in `projects/` without `.md`, such as `ai-skills` for `projects/ai-skills.md`.

Done when the filled template has gone out in a message of its own, and no question has been asked yet.

### 4. Ask, section by section

Begin only after the summary message has gone out.

Take the sections in the order **Sections** lists them.
Each question covers one part, or one section that has no parts, with its own full draft.
One call to the question tool may carry up to four such questions, in that order; a part that needs an earlier answer first waits for the next call.
The **Leak check** runs without a question; only a finding of its run is put to the user, as that section says.

- Lead each question with the recommended answer, so the user can accept it in a word.
- A section or part with nothing to change is **in step**: the summary reported it, so move on without asking.
- Show the **draft** in the question, in full: each file's proposed content, or for a file that exists, its diff, and each command the section would run, written out as it will run with its values filled in, such as `pre-commit install`.
  The user confirms only what they have read, so a one-line description of a file or a command is a summary, not a draft.
  When the question tool gives an option a preview, put the draft there: Claude Code's `AskUserQuestion` shows an option's `preview` as monospace Markdown, so the recommended option's preview holds the draft.
  Otherwise send the draft in a message just before the question.

Done when every section or part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft before it is written.
Collect every section's answer first: nothing is written, and no command that changes the home or its repo runs, until every presented section is confirmed or declined.
A section the user declines stays as it is, and the end report lists it as left for them.

Done when every presented section is confirmed, as drafted or as the user edited it, or declined.

### 6. Write

Write what each confirmed section proposed, and run its commands, in the order **Sections** lists them, since a later section needs what an earlier one writes: the home marker before the leak check runs.
Check each file's state again just before its write, so a write the home already holds is skipped.

The **Leak check** runs last, unasked, when any section wrote, and is the one section with a second round.
Its findings come from the files just written, so once it has run, put each finding to the user, confirm, and write, as that section says.

Done when every confirmed section's files are written or skipped as already held, each of its commands has run or failed with its message recorded for the end report, the leak check has run, and each leak finding has been put to the user and answered.

### 7. Report

Close with the **End report** section.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.

### Prerequisites

Check every prerequisite before any other section, then report all the missing ones together.
The check tests presence only: it never reads a version, a lock file or a lock hash, so an upstream update or the install layout never fails it.

This skill never installs a skill.
How a home installs its skills is the home's choice: project or user scope, copied or linked, vendored with a lock file, or a plugin.
An install by this skill would make that choice for the home, so it reports each missing set with a command the user runs, or adapts to the home's own method.

| Prerequisite | Present when | Fix when missing |
| --- | --- | --- |
| `kaizen` | `command -v kaizen` finds it | `uv tool install kaizen-kit` |
| A home `/setup-home` made | `projects/` holds the home's own page, one whose frontmatter `path:` names the root, written from `~` or absolute, and `AGENTS.md` or `CLAUDE.md` holds a `## Home` section | Install `setup-home` with the general install of `aaronsilinskas/ai-skills`, `npx skills add aaronsilinskas/ai-skills`, then run `/setup-home`; it checks Matt Pocock's skills and the engineering skills itself |
| A GitHub Issues tracker | `docs/agents/issue-tracker.md` has the shape of `/setup-matt-pocock-skills`' GitHub template, or of this skill's own seed that replaces it: its first line is `# Issue tracker: GitHub`, and it names `gh issue create` or `kaizen issue publish` | None this skill offers: it sets up only GitHub Issues homes, so on any other tracker the run stops with that reason. When the doc is absent, the user runs `/setup-matt-pocock-skills` |
| A GitHub `origin` | `git remote get-url origin` names a `github.com` repo, and `gh repo view <owner>/<repo>` reaches it | Add or fix the `origin` remote; when `gh` can't reach it, `gh auth login` with an account that can read the repo |
| Each skill set on the seed list | Its marker skill is present: the session already lists it among its skills, however it was installed, a plugin's skill (`<plugin>:<skill>`) included; otherwise it is a folder, or a link to one, in the repo's `.claude/skills/` or `.agents/skills/`, or the user's `~/.claude/skills/` or `~/.agents/skills/` | The whole set's install from the seed list |

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): one table row per skill set the home needs, with its marker skill and how to install the whole set.
It holds one set, `kaizen-workflows`, since `setup-home` checks the sets any home needs; the user grows it by adding rows, and the check reads the markers from it.
A set is a whole: check only its marker skill, and offer only the whole set's install, never one of its skills on its own.

Run the check from the root; it reads the seed list from this skill's `seeds/` folder, and prints one line per missing prerequisite, one line for all that `/setup-home` has yet to write, and a `stop:` line when the tracker is not GitHub Issues.
It exits 1 when it printed any of them:

```sh
sh <base directory>/scripts/prerequisites.sh
```

It also prints two lines the later sections read, so take each from here rather than reading it again:

- `github: <owner>/<repo>`, when `origin` names a GitHub repo: that is the home's **GitHub repo**, which the later sections fill in.
- `home page: projects/<page>.md, public: <true|false>`, for the home's own page: the page whose `path` names the root, quoted or not, with or without a trailing `/`.

A `stop:` line names a tracker other than GitHub Issues.
This skill writes the issue-tracker doc, the `### Issue tracker` pointer and the summary's tracker line for GitHub Issues only, so on any other tracker, tell the user that one-line reason, run no other section and write nothing, and end the run there.

A `missing skill set:` line names a set whose marker skill the folder check didn't find; drop each one whose marker the session already lists, as `<skill>` or `<plugin>:<skill>`.

When anything is missing, list every missing prerequisite in one message, one row per distinct fix:

- what `/setup-home` has yet to write is one row, naming the home's page or the `## Home` section or both, with the install and the `/setup-home` run in code blocks the user can copy;
- each missing skill set is its own row, with its name and its install from the seed list, a command in a code block the user can copy.

Close with an ask that names each fix, such as "Install `kaizen-workflows`, then run `/setup-home`".
Then stop: run no other section and write nothing, and tell the user to run this skill again once the fixes are in.

Done when nothing is missing, or the user has the full list of what is missing and its fixes and the run has stopped.

### Home marker and settings

Two parts, each proposed and confirmed on its own: the `KAIZEN_HOME` entry and the home marker: a new one on a new home, or its stale keys removed on an audit.
A part the home already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.

The **home path** is the root as a home writes it into its own files: `~/<path from your user directory>` when the root is under `$HOME`, so it holds no user name, and absolute otherwise.
The scripts that write it work it out themselves, from the repo's root and `$HOME`.
The home's **GitHub repo** is the `owner/repo` on the `github:` line the **Prerequisites** check printed.
The script prints it without the remote's URL, which can carry a token in its HTTPS form, so never print that URL yourself.

#### `KAIZEN_HOME`

`.claude/settings.json` holds one entry of this skill's, `env.KAIZEN_HOME` set to the home path, so sessions started in the home find it.
Its other entries, such as folder access and the `git stash` deny rule, are `setup-home`'s, and this part leaves them as they are.

This skill's `kaizen-home.sh` reads, proposes and writes the entry, working out the home path itself:

```sh
sh <base directory>/scripts/kaizen-home.sh check
sh <base directory>/scripts/kaizen-home.sh diff
sh <base directory>/scripts/kaizen-home.sh write
```

Propose only what is missing or wrong, from the state `check` prints:

- `missing: no settings file`, `missing: no env` or `missing: no KAIZEN_HOME`: add it.
- `differs: the home's root in another form`, such as absolute: propose the home path in its place.
- `differs: another root`: propose the home path in its place, without printing the old value, which may be another home's root.
  `check` never prints it, and `diff` shows it as `<another root>`, so print the entry with neither `cat` nor `sed`.
- `in step`: nothing to change.

`diff` prints the proposal: the diff of the file, or its whole content when the file is absent.
On confirmation, `write` changes only that entry's text: it replaces the value, or adds the entry last in `env`, or `env` last in the file, in the spacing of the members beside it, and keeps every other byte, so `setup-home`'s compact arrays stay as they are; an absent file is created with two-space JSON indent and a trailing newline.
It prints `written:`, or `in step:` when the file already holds the entry.
A file that is not a JSON object, or whose `env` is not an object, is a finding: every command prints its `finding:` line and exits 2, and writes nothing.
Say which, propose no edit, and list it in the end report as left for the user.

Done when the file holds the entry, or the user declined it.

#### Home marker

On a new home, propose `kaizen.toml` at the root from [seeds/home-marker.toml](seeds/home-marker.toml), with `<owner>/<repo>` replaced by the home's GitHub repo and `<home path>` by the home path, and `allow` left empty.
This skill's `marker.sh` fills the seed, working out the home path itself, and checks, prints or writes the marker, with the home's GitHub repo as its argument:

```sh
sh <base directory>/scripts/marker.sh check <owner>/<repo>
sh <base directory>/scripts/marker.sh print <owner>/<repo>
sh <base directory>/scripts/marker.sh write <owner>/<repo>
```

`check` prints `missing` while `kaizen.toml` is absent.
`print` prints the filled file: show it in full.
`write` writes it only while `kaizen.toml` is still absent, and prints `written:`.

A marker that exists is the home's, whatever it holds, but for its **stale keys**, the ones kaizen no longer reads: `registry`, `pr_footer`, `auto_merge_comment_only` and `workflow_labels`, the last a key or its `[[workflow_labels]]` tables.
`synced_version` is no stale key: kaizen still reads it, and refuses an install older than it.
On an existing marker, `check` prints a `stale: <key>` line per stale key, the part's state **differs**, or `in step` when there is none.
Propose removing them, with the diff `sh <base directory>/scripts/marker.sh print <owner>/<repo> | diff -u kaizen.toml -` shows, since `print` then prints the marker without them.
On confirmation, `write` removes them, every other line kept, and prints `written:`, or `in step:` when none is left.
An existing marker with no stale key proposes nothing.

The marker's `own` list holds the home's repo and path, which a public home's leak check then refuses wherever the home's files hold them, the marker and the home's page included.
When the **Prerequisites** check's `home page:` line ends `public: true`, say so beside the marker, and let the user decide whether to make the repo private before the **Leak check** section runs.

Write the marker after this section's other write, so a run stopped partway leaves no marker and a rerun still takes the new-home path.
The **Leak check** section's run after the writes parses the marker first, so it checks the marker too: its refusal naming `kaizen.toml` is a finding of this part.

Done when the marker exists with no stale key and the **Leak check** run shows no refusal naming `kaizen.toml`, or the user declined the marker or the stale keys' removal.

### Hook entries

The home's `.pre-commit-config.yaml` runs every kaizen **hook entry**, and its git hook is installed.
[seeds/hook-entries.yaml](seeds/hook-entries.yaml) holds every hook entry, in one `repo: local` item.
For what each hook does, point the user to `kaizen hook --help` and `kaizen hook <command> --help`; the home gets no hook doc.

**Read.** This skill's `hook-entries.sh` checks, prints and writes the config, from the home's root:

```sh
sh <base directory>/scripts/hook-entries.sh check
sh <base directory>/scripts/hook-entries.sh print | diff -u .pre-commit-config.yaml -
sh <base directory>/scripts/hook-entries.sh write
```

`check` prints `absent: .pre-commit-config.yaml` when there is no config, then a `missing: <id> (kaizen hook <command>)` line for each seed entry the config lacks, or `ok` when it lacks none.
An entry is present when the config holds its `entry: kaizen hook <command>` line, whatever its `id`, `name` or place.
Then `pre-commit: runs` or `pre-commit: does not run`, from `pre-commit --version`, since a version manager's shim, such as pyenv's, sits on the PATH even when no installed version holds `pre-commit`.
Its last line is `git hook: installed` or `git hook: not installed`; in a linked worktree the second ends `, from the main checkout <dir>`, naming where the install belongs.

**Propose.**

- No config: the whole seed as `.pre-commit-config.yaml`; with no config to diff against, show the `print` output alone, which is the whole file.
- A config lacking entries: one new `repo: local` item holding only the missing seed entries, appended as the last item of `repos:` at the indent the config's other items use; show the diff the second command prints.
  The user's own items and hooks, and every kaizen entry already there, stay exactly as they are, even one whose fields differ from the seed.
  A `finding:` line, for a `repos:` that is no block list, proposes no write: list it in the end report as left for the user.
- The git hook not installed: run `pre-commit install` from the home's root, after the config write.
  When `check` prints `pre-commit: does not run`, propose no command: tell the user to install `pre-commit` (for example `uv tool install pre-commit`), then run `pre-commit install` in the home's root.
  A refusal from `pre-commit install`, such as one over `core.hooksPath`, is reported as the tool printed it, for the user to settle.

**Write.** After confirmation, run `write`: it writes the draft and prints `written:`, or `in step:` when the config already holds every entry, every other byte of the config kept.

Run `pre-commit install` only in the home's main checkout, where `hook-entries.sh`'s `git hook:` line names no other checkout.
Every worktree shares one git hook, so an install from a linked worktree breaks every commit once that worktree is gone.
In a linked worktree, leave the install to the user, naming the main checkout the script printed as the place to run it.

The section is in step when the config holds every seed entry and the git hook is installed.

### Doc pointers and overlay

Three parts, each proposed and confirmed on its own: the issue-tracker doc, the starter home overlay and the `## Agent skills` pointers.
They point the home's agent docs at the `kaizen-workflows` skill, which carries the workflow rules, so this section writes no workflow doc into `docs/agents/`: no `workflows.md`, `implement.md`, `implement-spec.md`, `issue-conventions.md` or `pre-commit-hooks.md`.
A part the home already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.

#### Issue-tracker doc

`/setup-matt-pocock-skills` seeds `docs/agents/issue-tracker.md`, but the file is the home's, and this part writes it whole from [seeds/issue-tracker.md](seeds/issue-tracker.md).
The seed sends every issue operation to `kaizen-workflows`' issue conventions, so the home holds one set of issue commands.
The one thing a home keeps from its file is the value of its **PR flag**, the "PRs as a request surface" flag that `/triage` reads, such as `yes` or `no`.
Every other line comes from the seed, the pull-request commands beside the flag included, so a fix to the seed reaches every home on its next run.

Read the flag with this skill's script, from the home's root:

```sh
sh <base directory>/scripts/pr-flag.sh docs/agents/issue-tracker.md
```

It prints the flag's value, or `no` when the file is absent or holds no flag line.
The flag's line reads `**PRs as a request surface: no.**`, its bold closing after the full stop, so take the value from the script rather than a pattern of your own.

**Draft.** The seed, with `<flag>` replaced by that value.
This skill's `issue-tracker.sh` builds it, reading the flag through `pr-flag.sh` itself, and checks, prints or writes it, from the home's root:

```sh
sh <base directory>/scripts/issue-tracker.sh check docs/agents/issue-tracker.md
sh <base directory>/scripts/issue-tracker.sh print docs/agents/issue-tracker.md | diff -u docs/agents/issue-tracker.md -
sh <base directory>/scripts/issue-tracker.sh write docs/agents/issue-tracker.md
```

`check` prints `in step`, `differs` or `missing`.
`print` prints the draft, so the second command shows its diff; when the file is `missing`, show the `print` output alone, which is the whole file.
`write` writes the draft and prints `written:`, or `in step:` when the file already equals it.

**Propose.**

- `check` prints `in step`: in step.
- Otherwise: propose the draft as the whole file, and show its diff whole, every line written out.
  The rewrite touches most of the file, and the user confirms only the lines they have read, so a long diff is still shown in full, never cut short with `...`.
  A rerun of `/setup-matt-pocock-skills` brings back its own version, and the next run proposes the draft again.

**Write.** After confirmation, run the `write` command.
When the user edited the draft, save it as they edited it to a file outside the home, such as one in your scratch folder, and pass that file to `write` as a second argument; the script writes its content in place of its own draft:

```sh
sh <base directory>/scripts/issue-tracker.sh write docs/agents/issue-tracker.md <edited draft>
```

Leave `triage-labels.md` and `domain.md` as they are: neither restates a rule `kaizen-workflows` gives.

#### Home overlay

`docs/agents/home-overlay.md` is the home's own file.

- The file exists: in step.
  Its rules are the home's, so this part never rewrites them.
- The file is absent: propose [seeds/home-overlay.md](seeds/home-overlay.md), and show it in full.
  This skill's `seed-copy.sh` copies a seed whole to a file that is still absent; it checks, prints or writes, from the home's root:

  ```sh
  sh <base directory>/scripts/seed-copy.sh check home-overlay.md docs/agents/home-overlay.md
  sh <base directory>/scripts/seed-copy.sh print home-overlay.md docs/agents/home-overlay.md
  sh <base directory>/scripts/seed-copy.sh write home-overlay.md docs/agents/home-overlay.md
  ```

  `check` prints `missing`, or `present` when the file exists, which is in step.
  `print` prints the seed, the draft to show.
  On confirmation, run `write`, which copies the seed only while the file is still absent, and prints `written:`, or `present, left as is:` when it exists.

#### `## Agent skills` pointers

Two pointers, both in whichever of `AGENTS.md` or `CLAUDE.md` at the root holds the `## Agent skills` block:

- the `### kaizen workflows` subsection, from [seeds/agent-skills-pointers.md](seeds/agent-skills-pointers.md);
- the `### Issue tracker` subsection `/setup-matt-pocock-skills` wrote, whose line sends issues through the `gh` CLI; [seeds/issue-tracker-pointer.md](seeds/issue-tracker-pointer.md) points it at `kaizen issue` and the issue conventions instead, with `<owner>/<repo>` replaced by the home's GitHub repo.

Find the file with this skill's `pointers.sh`, from the home's root:

```sh
sh <base directory>/scripts/pointers.sh find
```

It prints `block: <file>` for each file that holds the block, a `CLAUDE.md` linked to `AGENTS.md` counting once as `AGENTS.md`, or `block: none` when neither does.
When both files hold the block, ask the user which file to write.
Never create the other file.

This skill's `pointers.sh` checks, prints and writes both pointers, from the home's root, with the file that holds the block (`AGENTS.md` here) and the home's GitHub repo as arguments:

```sh
sh <base directory>/scripts/pointers.sh check AGENTS.md <owner>/<repo>
sh <base directory>/scripts/pointers.sh print AGENTS.md <owner>/<repo> | diff -u AGENTS.md -
sh <base directory>/scripts/pointers.sh write AGENTS.md <owner>/<repo>
```

`check` prints one line per pointer:

- `### kaizen workflows: missing`: the draft is appended as the block's last subsection.
- `### kaizen workflows: differs`: this skill writes the pointers, so the draft takes the subsection's place.
- `### Issue tracker: differs`: the filled seed takes the subsection's place.
- `### Issue tracker: absent, nothing to change`: `docs/agents/issue-tracker.md` carries the issue rules.
- `in step` for either: nothing to change for it.

The `### kaizen workflows` seed has a line naming `docs/agents/workflow-labels.md`, which `/setup-home` writes only on a GitHub Issues home; when that file is absent, the script leaves that line out of the draft.

`print` prints the whole file as `write` would leave it, so the second command shows the proposed edits as one diff of the file.
Every other line of the file stays as it is.

**Write.** After confirmation, run the `write` command: it writes through a link, such as a `CLAUDE.md` linked to `AGENTS.md`, and prints `written:`, or `in step:` when the file already holds both pointers.
When the user edited the draft, save the whole file as `print` printed it, with their edits, to a file outside the home, such as one in your scratch folder, and pass that file to `write` as a third argument; the script writes its content in place of its own draft:

```sh
sh <base directory>/scripts/pointers.sh write AGENTS.md <owner>/<repo> <edited draft>
```

Done when `issue-tracker.md` equals its draft, `home-overlay.md` exists, and the `## Agent skills` block holds the `### kaizen workflows` draft and, when it has an `### Issue tracker` subsection, the filled issue-tracker pointer, or the user declined what is missing.

### Registry keys

`setup-home` writes each page in the home's project registry, `projects/`, with three keys: `path`, `github` and `public`.
kaizen reads two more from the same frontmatter block, and this section adds whichever of them a page lacks:

- `check`: the project's check command, or `none` when it has nothing to run.
- `code_paths`: the paths a docs change may not touch, comma-separated.
  A page with no `code_paths` key makes `kaizen ticket start` and `kaizen ticket ship` refuse every docs change, and an empty `code_paths:` or `code_paths: ""` makes kaizen refuse the page, so a project with no code declares `code_paths: ,`, a list with no entries.

This section never rewrites a key a page already has, whatever its value: `path`, `github` and `public` are `setup-home`'s, and a `check` or `code_paths` the page holds is the user's.
It registers no project and writes no README line; registering one is `/setup-home add <path>`.

**Read.** For each page, every `projects/*.md` but `README.md`, run this skill's `registry-keys.sh` from the home's root:

```sh
sh <base directory>/scripts/registry-keys.sh check projects/<page>.md
```

It prints `in step` when the page sets both keys.
Otherwise it prints `check: set` or `check: missing`, then `code_paths: set` or `code_paths: missing`, each missing key followed by what the page's checkout holds for it, and then the draft:

- `candidate: <command> (<where found>, ...)`: one line per check candidate;
- `kept: <dir>/ (<group>)` and `dropped: <dir>/ (docs and agent files)`: one line per top-level folder;
- `draft: check: <command>` and `draft: code_paths: <code paths>`: the lines this section proposes.

A `finding:` line is a finding with no write, and names its fix: a page with no frontmatter block or no `path`, which the user settles with `/setup-home`, or a `path` that is not a git checkout's root, where the folder moved or isn't cloned here, and the user fixes the page or clones the project.
The script reads the **checkout**, the page's `path` with a leading `~` expanded, only with `git -C <dir>` and file reads: this section writes nothing there.

The script applies these rules, which say what each line means:

- **Check candidates** are the commands in the checkout's tracked files that check the project: they run its tests, linters, format or type checks, or a script named for checking.
  - `scripts/check.sh`, as `bash scripts/check.sh`, the one `kaizen project add` detects;
  - each `run:` step of a workflow in `.github/workflows/` whose command is a check, such as `bash scripts/check.sh`, `npm test`, `pytest` or `ruff check .`;
  - a package manifest's check or test entry at the checkout's root: a `check`, `test` or `lint` script in `package.json`, a `check`, `test` or `lint` target in a `Makefile` or `justfile`, or pytest configured in `pyproject.toml`.

  A workflow step that installs, sets up, builds, releases or deploys, such as `npm install --global <tool>`, `uv sync`, `uv build` or a release script, is no candidate, and neither is a `defaults:` block's `run:` key, which sets the shell or folder for the steps and runs nothing.
  A step in a release or deploy workflow is no candidate even when its name or script says check, such as `uv run python scripts/release_check.py`: it guards a release, not each change.
  A manifest in a subfolder, such as `kaizen/pyproject.toml`, is no candidate either, nor a step that runs in a subfolder through a `working-directory:`: it checks a package inside the project, not the project as a whole.
  One command found in several places, such as `scripts/check.sh` that a workflow step also runs, is one candidate.
- **Code paths** start from what `kaizen project add` detects, the top-level tracked directories.
  Kept is each one whose files run or ship, Markdown included, since a docs change's PR must never alter them:
  - code and scripts, such as `scripts/`, `src/`, `tests/` or `.github/`, and every other folder the dropped ones below leave out;
  - skills, `skills/`, whose `SKILL.md` files are the instructions the project ships;
  - plugins, `plugins/`, with their hooks, commands and skills;
  - manifest folders, such as `.claude-plugin/`, whose manifests set what installs and at which version.

  Dropped is each holding only docs or agent files the project doesn't ship: `docs/`, `projects/`, `wiki/`, `.claude/`, `.agents/`, and any other folder holding Markdown or plain text with nothing beside it but images.
  No code path means the project holds no code: `code_paths: ,`.

When a line breaks a rule, such as a candidate that is no check, say so beside the draft and recommend the draft without it: the user confirms the edited lines.

**Propose.** Each page lacking a key is a part of its own, proposed and confirmed on its own, the home's page first, then the others in name order.
Its draft is the page's diff, from the same script:

```sh
sh <base directory>/scripts/registry-keys.sh print projects/<page>.md | diff -u projects/<page>.md -
```

It adds the `draft:` lines before the frontmatter's closing `---`:

- `check: <command>`, when the page lacks `check` and the checkout has exactly one candidate: recommend it, naming where it was found;
- `check: none`, when the page lacks `check` and the checkout has no candidate, so the project has nothing to run;
- `code_paths: <code paths>`, comma-separated, or `,` when there are none, when the page lacks `code_paths`.

Name the directories kept and dropped beside the draft, so the user confirms the code paths or edits them.

With several candidates, which one is the check command is the user's call, so the draft leaves `check` out.
The page's `check` is then a **finding**: its summary row's state is **finding**, naming the candidates, or **missing** when the page lacks `code_paths` too, with the candidates named beside the `code_paths` draft.
When its part is asked, list the candidates beside the draft, so the user can add one to it; otherwise ask nothing about them.

The section is **in step** when every page sets both `check` and `code_paths`.

**Write.** After confirmation, run the script's `write`:

```sh
sh <base directory>/scripts/registry-keys.sh write projects/<page>.md
```

It writes the draft lines and prints `written:`, or `in step:` when nothing is left to add.
When the user edited the draft, or added a candidate, pass the confirmed lines as arguments instead, each one whole, and the same lines to `print` to show their diff:

```sh
sh <base directory>/scripts/registry-keys.sh write projects/<page>.md "check: npm test" "code_paths: src/, scripts/"
```

Either way it leaves out a line whose key the page already sets, so a write never rewrites one, and refuses a value kaizen would refuse, such as an empty `code_paths:`.

A page's `check`, when it has several candidates and the user added none, stays unset: the end report lists it under **Left for you**, with the candidates.

Done when every readable page sets `code_paths`, and sets `check` or has its several candidates recorded for the end report, or the user declined what is missing, and every finding is recorded for the end report.

### Leak check

The **leak check** refuses text in the home's files that points outside the home: a local path or a repo of the home's owners that the home neither registers nor allows, and in a public project, the home's own repo and path (ADR 0002).
Its fixes edit what the other sections wrote, so it runs after their writes; while exploring, run it only when the marker already exists.
On a run that writes nothing, that run while exploring is its only one: the files are unchanged, so it does not run again in step 6.
Run it without asking: the user is asked only about a finding, never whether to run the check.
A run that finds nothing puts the section **in step**, in the summary and in the end report, whether it ran while exploring or after the writes.

**New files.** The check searches tracked files only (`git grep` over the working tree), so a file the sections created and the user has not yet added is invisible to it.
So running the check after the other sections' writes starts by marking each file the sections created **intent-to-add**, through this skill's script, from the home's root, with each file its own argument:

```sh
sh <base directory>/scripts/intent-to-add.sh kaizen.toml .pre-commit-config.yaml docs/agents/home-overlay.md
```

It marks each untracked file it is given and prints one line per file: `intent-to-add:`, `already tracked:`, or, for a file it could not mark, `ignored, not marked:` or `absent, not marked:`.
Intent-to-add records only the path, no content, so `git grep` reads the file from the working tree while a plain `git commit` still takes nothing from it until the user stages it.

**Read.** Run `kaizen project leak-check 2>&1` from the home's root.
A pass prints on stdout and a refusal on stderr, and both end with a `kaizen: exit <code>` line.

- `leak check found nothing in ...`: in step.
- A refusal starting `refused: leak check:`: each finding is an indented line `<file>:<line>: <rule> <match> (fix: ...)`, and the indented `fix:` line after them is the refusal's own fix, not a finding.
- A refusal starting `refused: home: <root>/kaizen.toml`: the marker is not well formed, a finding of **Home marker and settings**; put it to the user with the fix the refusal names.
- Any other refusal, such as a registry page kaizen can't parse: show it with the fix it names, propose no write, and list it in the end report as left for the user.

**Propose.** Put each finding to the user in plain words, one question per finding: what the text is, the file and line it sits on, why it points outside the home, and the fix you recommend, first, with the alternatives beside it.
Name the fix by what it does to the file, such as "replace `<a folder outside this home>` with `~/<dir>`", rather than by the rule or the table below, which are for choosing it.
Read the line around the match before choosing.

| Fix | When it fits | What it writes |
| --- | --- | --- |
| **Register** the project | The path is in, or the repo is, a project this home's sessions work on | Nothing: the user runs `/setup-home add <path>` from the home's root, which writes the project's page, then reruns this skill, whose **Registry keys** section adds its `check` and `code_paths` |
| **Allow** it in `kaizen.toml` | The text is this home's own fact that no page can cover: a tool's settings folder, such as `~/.config/<tool>`, or an archived repo of this home's | The match appended to `leak.allow` in `kaizen.toml`, a path written from `~` when it is under `$HOME`, every other line kept |
| **Remove** the text | The text is incidental, such as an example or a stale path, or it names work outside this home | The line rewritten without it, such as a placeholder `~/<dir>` for a path |

An own reference, in a public project, has one fix: remove the text, naming a skill in place of a link to the home's files.

A `leak.allow` entry names only this home's facts:

- the narrowest path that covers the match, never a parent folder that holds work outside this home, and never one holding the home's root, which kaizen refuses;
- an `owner/repo` this home's own work uses.

Homes never reference each other, so when the user can't say a match is this home's, recommend **Remove** and never allow it.
Show each proposed write as a diff, from the fix's script, run from the home's root.

- **Allow**: `marker.sh allow` appends the match to `leak.allow`, written from `~` when it is a path under `$HOME`, in the array's own layout, every other line kept.
  It refuses a path that is the home's root or a folder above it, printing a `refused:` line and writing nothing: recommend a narrower path, or **Remove**.

  ```sh
  sh <base directory>/scripts/marker.sh allow print <match> | diff -u kaizen.toml -
  sh <base directory>/scripts/marker.sh allow write <match>
  ```

- **Remove**: `leak-remove.sh` rewrites the finding's line with each occurrence of the match replaced by the replacement you chose, such as `~/<dir>`, every other line kept.

  ```sh
  sh <base directory>/scripts/leak-remove.sh print <file> <line> <match> <replacement> | diff -u <file> -
  sh <base directory>/scripts/leak-remove.sh write <file> <line> <match> <replacement>
  ```

  When the fix rewrites more of the line than the match, such as a skill's name in place of a link, pass the part of the line to drop as the match.

Each `write` prints `written:`, or `in step:` when the file already holds the fix.

**Write.** After confirmation, run each **Allow** and **Remove** `write`, then run `kaizen project leak-check` again and put any finding left to the user the same way.
A finding the user will register is listed in the end report with its `/setup-home add <path>` run.

Done when the leak check finds nothing, or each finding left has a fix the user declined or will run, and is listed in the end report.

### End report

Close every run with one report, also when the **Prerequisites** check stopped it (then it is that check's list of fixes).

The **Commit through a PR**, **Not leak-checked** and **Skill installs** bullets read their lists with one script, from the home's root, after the leak check:

```sh
sh <base directory>/scripts/end-report.sh
```

It prints typed lines, and nothing for a kind with no entry: `pending: <file> (intent-to-add)` and `pending: <file> (modified)`, then `switch: keep, on <branch>` or `switch: leave out, on <branch>` when any file is pending, then `not searched: <path>` and `skill install: <path>`.

- **Written**: each file created or changed, and each command run, such as `pre-commit install`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, from **Home marker and settings** to **Leak check**, one line for all of them; the **Prerequisites** check is a gate, not a section, so it has no entry.
- **Left for you**: each part of the home the user declined, and each finding about the home no section fixed, with the action that fixes it: a settings file that can't be edited, `pre-commit install` to run in the main checkout or once `pre-commit` is installed, each page's `check` left unset, with its check candidates, each page **Registry keys** couldn't read or whose `path` is no checkout, a `/setup-home add <path>` run for each project to register, and each leak finding or refusal left.
- **Skill problems**: each fault of this skill met during the run, such as one of its scripts or commands failing or printing a wrong result, or an instruction that didn't fit the home.
  A fault the run worked around goes here too, such as a command that failed and was rerun another way: the run recovered, but the skill still holds the fault.
  So whenever the run met one, the report holds this heading.
  Say what happened and how the run worked around it, and ask the user to report it as an issue on this skill's repo, `aaronsilinskas/ai-skills`.
  These are the skill's to fix, so they stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR**: whenever a `pending:` line printed, so on a run that wrote nothing too, such as a rerun after a run whose writes were never committed.
  The pending setup files are this run's and earlier runs', of two kinds:
  - `(intent-to-add)`: a file marked intent-to-add.
    Name those files that way, the name `git add -N` gives them, here and in every message about them: the index holds their paths but none of their content, so they are unstaged, and `git status` lists them as new files under the changes not staged for commit.
  - `(modified)`: a tracked file a section edits that is modified and uncommitted, such as `.claude/settings.json`, `AGENTS.md`, `docs/agents/issue-tracker.md` and the registry pages.
    A file outside those paths that a leak fix edited this run is pending too: add it from **Written**.

  Suggest committing them on a branch and merging through a PR, so the change is reviewed, and the `kaizen-leak-check` hook entry checks the new files at that commit.
  Give one code block the user can copy that runs from the new branch to the open PR, naming every pending file in place of a placeholder, so the commit carries the whole setup.
  For example, after a first run that created three files and edited the settings, `AGENTS.md`, the issue-tracker doc and one page:

  ```sh
  git switch -c setup-kaizen
  git add -- kaizen.toml .pre-commit-config.yaml docs/agents/home-overlay.md .claude/settings.json AGENTS.md docs/agents/issue-tracker.md projects/website.md
  git commit -m "Set up kaizen"
  git push -u origin HEAD
  gh pr create --fill
  ```

  Keep the `git switch` when the `switch:` line says `keep`, on the default branch, a detached HEAD or a default branch it could not find; leave it out when it says `leave out`, on another branch already.
  To leave a file marked intent-to-add out of the commit instead, `git reset -- <file>` unmarks it, leaving it untracked.
- **Not leak-checked**: when the leak check ran, each `not searched:` path, the files it did not search, apart from the skill installs, which the **Skill installs** bullet names.
  It searches tracked files and the ones marked intent-to-add, so a pass covers only those, never the whole home; a folder that is wholly untracked prints on one line, such as the docs `/setup-matt-pocock-skills` wrote and the user hasn't committed.
  Say they were not searched, and that committing them, or marking them with `git add -N -- <files>` and rerunning this skill, brings them into the check.
  No `not searched:` line: leave the bullet out.
- **Skill installs**: on every run the **Prerequisites** check didn't stop, one that wrote nothing included, while a `skill install:` line prints for any of `.agents/`, `.claude/skills/` or `skills-lock.json`, untracked, so a user who left the choice open hears it again.
  Name each one it lists once, here, and when the leak check ran, say it was not searched either.
  Say what each choice means, and leave it to the user:
  - committing them vendors the skills into the home, so every clone gets the same copies, each update arrives as a diff reviewed in a PR, and the leak check searches them;
  - leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
- **Restart**: when this run added or changed `env.KAIZEN_HOME`, tell the user to restart the session in the home.
  A session reads its settings once, at its start, so until then `KAIZEN_HOME` keeps its old value in this session, and a `kaizen` command run outside the home's tree finds no home.

Done when the report holds every write, every in-step section, every leftover, every pending setup file, every untracked file the leak check skipped, every untracked skill install and every skill problem of this run, and its commands name real files.
