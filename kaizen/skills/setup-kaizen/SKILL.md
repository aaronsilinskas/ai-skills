---
name: setup-kaizen
description: "Set up a new kaizen home, or audit an existing one: its home marker, settings entries, hook entries, workflow labels, agent-doc pointers, starter registry and leak check. Run after /setup-matt-pocock-skills."
disable-model-invocation: true
---

# Setup kaizen

Make this repo a kaizen **home**, or keep an existing home in step.
The terms (**home**, **home marker**, **hook entry**, **workflow labels**, **home overlay**, **leak check**) are kaizen's, as its glossary defines them.

This is a prompt-driven skill, not a script: explore, present what you found, confirm with the user, then write.

**Reruns.** Every write is idempotent: each section's in-step test is the state its own write leaves, and each write is skipped when the home already holds it.
So a rerun straight after a full run reports every section **in step**, proposes nothing and ends with an empty **Written** list.
A rerun after a partial run, stopped partway or with parts declined, proposes only what is left, whichever path it takes: a run stopped before the marker write is still a new home, and one stopped after it is an audit, which runs the same sections.

It builds on the output of `/setup-matt-pocock-skills`, which is user-invoked.
When that output is missing, tell the user to run `/setup-matt-pocock-skills`, then run this skill again.

The seed files this skill writes from are in [seeds/](seeds/).

## Process

### 1. Choose the path

Find the repo's root with `git rev-parse --show-toplevel`.
A repo with no `kaizen.toml` at its root is a **new home**; one with a `kaizen.toml` there is an existing home, and the run is an **audit**.
Both paths run the same sections, and each section proposes only what the home lacks.

First refuse a home that would not stand apart from another:

- a `kaizen.toml` in a directory above the root, so this repo sits inside another home;
- `KAIZEN_HOME` set to a root other than this one.

Run this from the root; it prints a refusal only, never the other root's path:

```sh
root=$(pwd -P)
d=$(dirname "$root")
while [ "$d" != / ]; do
  [ -f "$d/kaizen.toml" ] && { echo "refused: this repo sits inside another home"; break; }
  d=$(dirname "$d")
done
if [ -n "${KAIZEN_HOME:-}" ]; then
  named=$(cd "${KAIZEN_HOME/#\~/$HOME}" 2>/dev/null && pwd -P)
  [ "$named" = "$root" ] || echo "refused: KAIZEN_HOME names a root other than this repo"
fi
```

On a refusal, tell the user which check refused and its fix, then stop, writing nothing.
Homes never reference each other, so the refusal names neither the other home nor its path.
The fix for a home above: make the home in a repo outside every home.
The fix for `KAIZEN_HOME`: unset it, or start a fresh session in this repo, then run this skill again.

Done when neither check refused, and you know whether the run is a new home or an audit.

### 2. Explore

Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Then explore one section at a time, in the order **Sections** lists them, running that section's **Read** in calls of its own: the files, seeds and commands it names, and nothing another section reads.
A section's seeds are read when that section runs, so each output stays short enough to read whole.
Test a file's presence (`[ -f <file> ]`) before reading it, so an absent file is a state you record rather than a failed command.

Done when you know each section's current state and what it would propose.

### 3. Send the summary

Send the **summary** as a plain message, before any question: a table with one row per section and part under **Sections**, the **Prerequisites** aside, each marked **in step**, **missing** or **differs**, with a few words on what is missing or differs.
The **Leak check** row gives what its run found, or, when the marker or the home's page doesn't exist yet, says it runs after the writes.
It is the user's map of the whole home, so send it on every run: a new home, an audit, and a rerun where every row is in step.

Done when the summary table has gone out in a message of its own, and no question has been asked yet.

### 4. Ask, section by section

Take the sections in the order **Sections** lists them: one section, one answer, then the next.
A section whose parts are confirmed on their own asks once per part.
The **Leak check** runs without a question; only a finding of its run is put to the user, as that section says.

- Lead each question with the recommended answer, so the user can accept it in a word.
- A section or part with nothing to change is **in step**: the summary reported it, so move on without asking.
- Show the **draft** in the question, in full: each file's proposed content, or for a file that exists, its diff, and each command the section would run, written out as it will run with its values filled in, such as each `gh label create` or `pre-commit install`.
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

Write what each confirmed section proposed, and run its commands, in the order **Sections** lists them, since a later section needs what an earlier one writes: the home marker and the registry page before the leak check runs.
Check each file's state again just before its write, so a write the home already holds is skipped.

The **Leak check** runs last, unasked, and is the one section with a second round.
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
| The output of `/setup-matt-pocock-skills` | `AGENTS.md` or `CLAUDE.md` holds a `## Agent skills` block, and `docs/agents/` holds `issue-tracker.md`, `triage-labels.md` and `domain.md` | The user runs `/setup-matt-pocock-skills`; it ships with Matt Pocock's skills, so when that set is missing too, its row comes first |
| A GitHub `origin` | `git remote get-url origin` names a `github.com` repo, and `gh repo view <owner>/<repo>` reaches it | Add or fix the `origin` remote; when `gh` can't reach it, `gh auth login` with an account that can read the repo |
| Each skill set on the seed list | Its marker skill is present: the session already lists it among its skills, however it was installed, a plugin's skill (`<plugin>:<skill>`) included; otherwise it is a folder, or a link to one, in the repo's `.claude/skills/` or `.agents/skills/`, or the user's `~/.claude/skills/` or `~/.agents/skills/` | The whole set's install from the seed list |

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): one table row per skill set the home needs, with its marker skill and how to install the whole set.
It holds three sets: Matt Pocock's skills (marker `setup-matt-pocock-skills`), the engineering skills of `aaronsilinskas/ai-skills` (marker `to-idea`) and `kaizen-workflows`; the user grows it by adding rows, and the check reads the markers from it.
A set is a whole: check only its marker skill, and offer only the whole set's install, never one of its skills on its own.

Run this from the root, with `seeds` set to the absolute path of this skill's `seeds/` folder; it prints one line per missing prerequisite, and one line for all the missing output of `/setup-matt-pocock-skills`:

```sh
seeds=<this skill's seeds/ folder>
command -v kaizen >/dev/null || echo "missing: kaizen on the PATH"
block=
for f in AGENTS.md CLAUDE.md; do
  [ -f "$f" ] && grep -q '^## Agent skills' "$f" && block=1
done
mp=
[ -n "$block" ] || mp="the ## Agent skills block"
for f in issue-tracker triage-labels domain; do
  [ -f "docs/agents/$f.md" ] || mp="${mp:+$mp, }docs/agents/$f.md"
done
[ -z "$mp" ] || echo "missing, from /setup-matt-pocock-skills: $mp"
url=$(git remote get-url origin 2>/dev/null)
repo=$(printf '%s\n' "$url" | sed -nE 's#^(https://|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\2#p' | sed 's/\.git$//')
if [ -z "$url" ]; then
  echo "missing: an origin remote"
elif [ -z "$repo" ]; then
  echo "missing: a GitHub origin"
else
  gh repo view "$repo" >/dev/null 2>&1 || echo "missing: gh can't reach the origin repo"
fi
sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$seeds/prerequisite-skills.md" | while read -r m set; do
  for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    [ -d "$d/$m" ] && continue 2
  done
  echo "missing skill set: $set (no $m)"
done
```

A `missing skill set:` line names a set whose marker skill the folder check didn't find; drop each one whose marker the session already lists, as `<skill>` or `<plugin>:<skill>`.

When anything is missing, list every missing prerequisite in one message, one row per distinct fix:

- the output of `/setup-matt-pocock-skills` is one row, naming each missing file and the block;
- each missing skill set is its own row, with its name and its install from the seed list, a command in a code block the user can copy;
- Matt Pocock's skills' row links his install docs and shows, beside the link, the command they give today for the agent running this skill: read their **Installation** section at run time, for example with `gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw'`, and give the link alone when it can't be read.

Close with an ask that names each missing set, such as "Install Matt Pocock's skills and `kaizen-workflows`, then run `/setup-matt-pocock-skills`".
Then stop: run no other section and write nothing, and tell the user to run this skill again once the fixes are in.

Done when nothing is missing, or the user has the full list of what is missing and its fixes and the run has stopped.

### Home marker and settings

Three parts, each proposed and confirmed on its own: the settings entries, the `.gitignore` line and, on a new home, the home marker.
A part the home already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.

The **home path** is the root as a home writes it into its own files: `~/<path from your user directory>` when the root is under `$HOME`, so it holds no user name, and absolute otherwise.
Compute it from `git rev-parse --show-toplevel` and `$HOME`.
The home's **GitHub repo** is the `owner/repo` that `git remote get-url origin` names, in SSH or HTTPS form, without `.git`.
Never print that URL itself: an HTTPS remote can carry a token.

#### Settings entries

`.claude/settings.json` holds three entries of this skill's:

- `env.KAIZEN_HOME` set to the home path, so sessions started in the home find it;
- the git stash deny rule, `"Bash(git stash*)"` and `"Bash(git -C * stash*)"` in `permissions.deny`, since every worktree of a repo shares one stash;
- `permissions.additionalDirectories` holding exactly the registered projects' directories: the `path:` in the frontmatter of each page in `projects/` (its `README.md` aside), except the page whose path is the home's root.
  On a new home with no `projects/` folder, that set is empty.

Compare each entry with the file, and propose only what is missing or wrong:

- `KAIZEN_HOME` absent: add it.
  Set to the home's root in another form, such as absolute: propose the home path in its place.
  Set to any other root: propose the home path in its place, without printing the old value, which may be another home's root.
- A deny entry absent: append it after the entries already there.
- A registered directory absent from `additionalDirectories`: append it, from `~` when it is under `$HOME`.
  An entry naming no registered project: propose removing it, one line each, since the user may decline any of them.
  An entry naming a registered directory in another form, such as absolute for a `~` path, matches it and stays.

Show the proposal as a diff of the file, or its whole content when the file is absent.
On confirmation, edit the file in place: change only those entries, and keep every other key and entry, in order.
When the file is absent, create it with two-space JSON indent and a trailing newline.
A file that is not a JSON object, or whose `env` or `permissions` is not an object, or whose `deny` or `additionalDirectories` is not a list, is a finding: say which, propose no edit, and list it in the end report as left for the user.

Done when the file holds all three entries, or the user declined what it lacks.

#### `.gitignore`

The ticket worktrees folder is `.claude/worktrees/`.
`.gitignore` ignores it when a line, its leading and trailing `/` and whitespace stripped, is `.claude/worktrees`; then this part is in step.
Otherwise propose appending `.claude/worktrees/` on its own line, after a newline if the file lacks a final one, or creating `.gitignore` with that one line.

#### Home marker

On a new home, propose `kaizen.toml` at the root from [seeds/home-marker.toml](seeds/home-marker.toml), with `<owner>/<repo>` replaced by the home's GitHub repo and `<home path>` by the home path, and `allow` left empty.
Show the filled file in full.
On an audit the marker exists: this part proposes nothing.

Write the marker after this section's other writes, so a run stopped partway leaves no marker and a rerun still takes the new-home path.

After writing it, check that it parses, unless the **Project registry** write is confirmed.
With the registry write confirmed, the **Leak check** section's run after it parses the marker first and stands in for this check, which on a new home with no `projects/` yet always refuses.
To check, run `kaizen project leak-check 2>&1` from the root.
kaizen parses the marker and checks its `leak` table before it looks for the `projects/` folder, so on a new home a malformed marker refuses first, even with no registry yet.

- A refusal starting `refused: home: <root>/kaizen.toml` is a finding: the marker is not well formed.
  Show the refusal and propose the fix it names.
- Any other result means the marker parsed.
  A refusal that the home has no registry folder, or that the root is not a registered project's checkout, belongs to the registry, which the **Project registry** section writes.

Done when the marker exists and its check, or the **Leak check** run standing in for it, shows no refusal naming `kaizen.toml`, or the user declined the marker.

### Hook entries

The home's `.pre-commit-config.yaml` runs every kaizen **hook entry**, and its git hook is installed.
[seeds/hook-entries.yaml](seeds/hook-entries.yaml) holds every hook entry, in one `repo: local` item.
For what each hook does, point the user to `kaizen hook --help` and `kaizen hook <command> --help`; the home gets no hook doc.

**Read.**

- `.pre-commit-config.yaml` at the root, or its absence.
- Which seed entries the config lacks.
  An entry is present when the config holds its `entry: kaizen hook <command>` line, whatever its `id`, `name` or place.
- Whether the git hook is installed: the file `git rev-parse --git-path hooks/pre-commit` names exists and contains `File generated by pre-commit`.
- Whether `pre-commit` is on the PATH (`command -v pre-commit`).

**Propose.**

- No config: write the whole seed as `.pre-commit-config.yaml`, and show it.
- A config lacking entries: append one new `repo: local` item holding only the missing seed entries as the last item of `repos:`, at the indent the config's other items use, and show the diff.
  The user's own items and hooks, and every kaizen entry already there, stay exactly as they are, even one whose fields differ from the seed.
- The git hook not installed: run `pre-commit install` from the home's root, after the config write.
  When `pre-commit` is not on the PATH, propose no command: tell the user to install `pre-commit` (for example `uv tool install pre-commit`), then run `pre-commit install` in the home's root.
  A refusal from `pre-commit install`, such as one over `core.hooksPath`, is reported as the tool printed it, for the user to settle.

Run `pre-commit install` only in the home's main checkout, where `git rev-parse --path-format=absolute --git-dir --git-common-dir` prints one directory twice.
Every worktree shares one git hook, so an install from a linked worktree breaks every commit once that worktree is gone.
In a linked worktree, leave the install to the user, naming the main checkout as the place to run it.

The section is in step when the config holds every seed entry and the git hook is installed.

### Workflow labels

The home's repo holds every workflow label, as its seed has it, and `docs/agents/workflow-labels.md` lists them with the role each marks.
The label set is [seeds/workflow-labels.json](seeds/workflow-labels.json), a copy of kaizen's own set, the one `kaizen project labels` creates in a project's repo.
`kaizen issue publish` refuses a label the repo lacks, so each workflow label the workflows apply must exist there.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).
This section never touches `triage-labels.md`, which keeps its mapping of the triage roles.

Two parts, each proposed and confirmed on its own: the **labels** and the **doc**.

**Read.** Take the repo from `origin` with `gh repo view --json nameWithOwner -q .nameWithOwner`, then list its labels:

```sh
gh label list -R <owner/repo> --limit 1000 --json name,color,description
```

Compare each seed label with the label of the same name, colours lowercased:

- **missing**: no label of that name;
- **differs**: the colour or description is not the seed's;
- **in step**: both match.

Record the labels that come out missing, the **missing set**, and those that differ, the **differing set**, each with its current colour and description: the preview and the write work from them.

Read `docs/agents/workflow-labels.md` and compare it with the seed, byte for byte.

**Propose the labels.** The labels part is in step when both sets are empty.
Otherwise ask one question whose preview holds a table like this one, then the commands:

| Label | Change | Current colour | Seed colour | Current description | Seed description |
| ----- | ------ | -------------- | ----------- | ------------------- | ---------------- |
| `idea` | create | | `c5def5` | | Idea captured to revisit later |
| `spec` | update | `ededed` | `5319e7` | Spec | Published, grilled spec ready for to-tickets |

One row per label in the two sets, the creates first; a create's current cells stay empty.
Below the table, each command as it will run:

- for each label in the missing set, `gh label create <name> -R <owner/repo> --color <color> --description "<description>"`;
- for each label in the differing set, `gh label edit <name> -R <owner/repo> --color <color> --description "<description>"`, with the seed's colour and description.

The differing labels get one yes/no, never a question per label: "Update these N labels to the seed's colour and description?"
When the part has only creates, or only updates, the options are **Yes** (recommended) and **No**.
When it has both, the options are **Create and update** (recommended), **Create only** and **Neither**, so the update stays its own yes/no.
Labels are shared by the whole repo, so the table shows exactly what each update replaces.
On a declined update, the end report notes it once, as one line naming the labels left as they are.

**Propose the doc.** The doc part is in step when the file matches the seed.
Otherwise ask its own question, whose preview holds the seed as the file's content when it is missing, or its diff against the file when they differ.
On an existing home that file is a frozen copy from kaizen's last sync, and the diff shows how it moves to the seed.

**Write the labels.** After confirmation, run one create command per label in the missing set and, when the updates were confirmed, one edit command per label in the differing set, each built from its set and the seed, so the commands cover exactly the labels the Read step found.
Never pass `--force` to `gh label create`: an existing label changes only through a confirmed `gh label edit`.
When a command fails, report it with gh's message and carry on with the rest.

Then verify with exactly one more run of the Read step's `gh label list`, after every create and edit, and read its output directly.
Check that each created label is now there, and that each updated label now has the seed's colour and description.
Off a terminal `gh label create` and `gh label edit` print nothing on success, so this list is the only sign they took; report a label it shows wrong as a failed command.

**Write the doc.** After confirmation, write the file from the seed.

Done when every seed label exists in the repo, each differing label is updated or its update declined, as the one verifying list shows, and `docs/agents/workflow-labels.md` matches its seed or its part was declined.

### Doc pointers and overlay

Three parts, each proposed and confirmed on its own: the issue-tracker doc, the starter home overlay and the `## Agent skills` pointers.
They point the home's agent docs at the `kaizen-workflows` skill, which carries the workflow rules, so this section writes no workflow doc into `docs/agents/`: no `workflows.md`, `implement.md`, `implement-spec.md`, `issue-conventions.md` or `pre-commit-hooks.md`.
A part the home already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.

#### Issue-tracker doc

`/setup-matt-pocock-skills` seeds `docs/agents/issue-tracker.md`, but the file is the home's, and this part writes it whole from [seeds/issue-tracker.md](seeds/issue-tracker.md).
The seed sends every issue operation to `kaizen-workflows`' issue conventions, so the home holds one set of issue commands.
The one part of the file a home keeps is its **PR section**: the lines from `## Pull requests as a triage surface` to the next `## ` heading or the file's end, which hold the "PRs as a request surface" flag that `/triage` reads and the `gh pr` commands it uses.

**Draft.** The seed up to its PR section, then the PR section:

- the file has one: that section exactly as the file holds it, so its flag keeps its value;
- the file has none: the seed's, with `<flag>` replaced by `no`.

**Propose.**

- The file equals the draft: in step.
- Otherwise: propose the draft as the whole file, and show the diff.
  A rerun of `/setup-matt-pocock-skills` brings back its own version, and the next run proposes the draft again.

Leave `triage-labels.md` and `domain.md` as they are: neither restates a rule `kaizen-workflows` gives.

#### Home overlay

`docs/agents/home-overlay.md` is the home's own file.

- The file exists: in step.
  Its rules are the home's, so this part never rewrites them.
- The file is absent: propose [seeds/home-overlay.md](seeds/home-overlay.md), and show it in full.

#### `## Agent skills` pointers

The pointers are the `### kaizen workflows` subsection in [seeds/agent-skills-pointers.md](seeds/agent-skills-pointers.md).
They go in whichever of `AGENTS.md` or `CLAUDE.md` at the root holds the `## Agent skills` block.
When both hold one, ask the user which file to write.
Never create the other file.

The block runs from its `## Agent skills` line to the next `## ` heading or the end of the file.

- The block holds no `### kaizen workflows` heading: propose appending the seed as the block's last subsection, with a blank line before it and one after when another `## ` section follows, and show the diff.
- The subsection exists and matches the seed: in step.
- The subsection differs from the seed: this skill writes the pointers, so propose the seed in its place, and show the diff of that subsection.

Every other line of the file stays as it is.

**Write.** After each part's confirmation, make its edit, checking just before it that the home still lacks what the part proposed.

Done when `issue-tracker.md` equals its draft, `home-overlay.md` exists, and the `## Agent skills` block holds the seed's subsection, or the user declined what is missing.

### Project registry

The home's **project registry** is the `projects/` folder beside `kaizen.toml`, one page per project.
Every `kaizen` command that serves a home, all but `kaizen home init`, refuses a home without that folder, and `kaizen project leak-check` runs only from a registered project's checkout, so the home needs the folder and its own page before the **Leak check** section can run.
This section writes only that starter: the registry's README and the home's own page.
Registering other projects, and settling a page's keys, stays with `kaizen project add`, whose `--help` explains each key; a later round of this skill takes that over.

**Read.**

- `projects/README.md`, or its absence.
- The home's page: the page in `projects/`, `README.md` aside, whose frontmatter `path:` names the home's root, written from `~` or absolute.
- The **page name**: the repo part of the home's GitHub repo, as **Home marker and settings** reads it, and whether `projects/<page name>.md` exists.
- Whether the home's repo is public: `gh repo view <owner>/<repo> --json visibility -q .visibility` prints `PUBLIC` for a public one.
- The home's **check candidates**, the commands in its tracked files that could be its check command:
  - `scripts/check.sh`, as `bash scripts/check.sh`, the one `kaizen project add` detects;
  - each `run:` step of a workflow in `.github/workflows/`;
  - a package manifest's check or test entry, such as a `check`, `test` or `lint` script in `package.json`, a `check` or `test` target in a `Makefile` or `justfile`, or a test tool configured in `pyproject.toml`.

  No candidate means the home has nothing to run, which a page declares as `check: none`.
- The home's **code paths**, the paths a docs change may not touch.
  Start from what `kaizen project add` detects, the top-level tracked directories: the first segment of each path `git ls-files` prints that holds a `/`, with a trailing `/`.
  Keep each one holding code or scripts, such as `scripts/`, `src/`, `tests/` or `.github/`, and drop each holding only docs or agent files, such as `docs/`, `projects/`, `wiki/` or `.claude/`.

  No code path means the home holds no code, which the page declares as `code_paths: ,`, a list with no entries.
  An empty `code_paths:` or `code_paths: ""` makes kaizen refuse the page, and a page with no `code_paths` key makes `kaizen ticket start` and `kaizen ticket ship` refuse every docs change.

**Propose.**

- No README: [seeds/registry-readme.md](seeds/registry-readme.md) as `projects/README.md`, with `<repo>` replaced by the page name, shown in full.
- No page names the home's root: [seeds/home-page.md](seeds/home-page.md) as `projects/<page name>.md`, with `<home path>` and `<owner>/<repo>` filled as in the home marker, `<repo>` replaced by the page name, `<public>` by `true` for a public repo and `false` otherwise, and `<code paths>` by the code paths, comma-separated, or by `,` when there are none, shown in full.
  Name the directories kept and dropped beside the page, so the user confirms the code paths or edits them.
  With no check candidate, add the line `check: none` after `public:` and drop the **Still to settle** list, whose one item is `check`.
  With any candidate, leave `check` unset and name the candidates beside the page: which one is the check command is the user's call.
  When the README exists and its `## Pages` list lacks a link to the page, also propose the line `- [<page name>](<page name>.md)` in that list, in name order, or a `## Pages` section holding it at the README's end; show the diff.
- `projects/<page name>.md` exists but names another path: a finding, with no write proposed.
  The user renames one of the two projects; list it in the end report.
- A page names the home's root: in step, whatever its keys say, since this section never rewrites a page.

A public home's leak check refuses the home's own repo and path wherever its files hold them, its marker and page included.
When the repo is public, say so beside the page, and let the user decide whether to make it private before the **Leak check** section runs.

**Write.** After confirmation, write the README first, then the page, checking just before each write that the file is still absent.
Fill each from its seed file rather than typing it out, so the written file is the seed with only its placeholders replaced, such as, from the root with `seeds` set as in **Prerequisites**:

```sh
sed -e "s|<home path>|$home_path|g" -e "s|<owner>/<repo>|$owner_repo|g" -e "s|<repo>|$page|g" -e "s|<public>|$public|g" \
  -e "s|<code paths>|$code_paths|g" "$seeds/home-page.md" > "projects/$page.md"
```

Then make the page's `check: none` edit, when it has one, in place.
The page's `check`, when it has none, stays unset: the end report lists it as left for the user, who adds it to the page.

Done when `projects/README.md` exists and a page names the home's root, or the user declined what is missing.

### Leak check

The **leak check** refuses text in the home's files that points outside the home: a local path or a repo of the home's owners that the home neither registers nor allows, and in a public project, the home's own repo and path (ADR 0002).
Its fixes edit what the other sections wrote, so it runs after their writes; while exploring, run it only when the marker and the home's page already exist.
Run it without asking: the user is asked only about a finding, never whether to run the check.

**New files.** The check searches tracked files only (`git grep` over the working tree), so a file the sections created and the user has not yet added is invisible to it.
So running the check after the other sections' writes starts by marking each such file **intent-to-add**: `git add -N -- <file>...`, naming each file the sections wrote that `git ls-files --others --exclude-standard -- <file>` lists.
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
| **Register** the project | The path is in, or the repo is, a project this home's sessions work on | Nothing: the user runs `kaizen project add <name> <path>` from the home's root, which settles the page's keys, then reruns this skill |
| **Allow** it in `kaizen.toml` | The text is this home's own fact that no page can cover: a tool's settings folder, such as `~/.config/<tool>`, or an archived repo of this home's | The match appended to `leak.allow` in `kaizen.toml`, a path written from `~` when it is under `$HOME`, every other line kept |
| **Remove** the text | The text is incidental, such as an example or a stale path, or it names work outside this home | The line rewritten without it, such as a placeholder `~/<dir>` for a path |

An own reference, in a public project, has one fix: remove the text, naming a skill in place of a link to the home's files.

A `leak.allow` entry names only this home's facts:

- the narrowest path that covers the match, never a parent folder that holds work outside this home, and never one holding the home's root, which kaizen refuses;
- an `owner/repo` this home's own work uses.

Homes never reference each other, so when the user can't say a match is this home's, recommend **Remove** and never allow it.
Show each proposed write as a diff.

**Write.** After confirmation, make each **Allow** and **Remove** edit, then run `kaizen project leak-check` again and put any finding left to the user the same way.
A finding the user will register is listed in the end report with its `kaizen project add` command.

Done when the leak check finds nothing, or each finding left has a fix the user declined or will run, and is listed in the end report.

### End report

Close every run with one report, also when the **Prerequisites** check stopped it (then it is that check's list of fixes).

- **Written**: each file created or changed, and each command run, such as a `gh label create` or `pre-commit install`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, from **Home marker and settings** to **Leak check**, one line for all of them; the **Prerequisites** check is a gate, not a section, so it has no entry; labels are part of **Workflow labels**, never an entry of their own.
- **Left for you**: each part of the home the user declined, and each finding about the home no section fixed, with the action that fixes it: a settings file that can't be edited, `pre-commit install` to run in the main checkout or once `pre-commit` is installed, the home page's `code_paths` key when an existing page has none, its `check` key when the page has none (with the check candidates found, or `check: none` when there were none), a `kaizen project add` command for each project to register, and each leak finding or refusal left.
- **Skill problems**: each fault of this skill met during the run, such as one of its scripts failing or printing a wrong result, or an instruction that didn't fit the home.
  Say what happened and how the run worked around it, and ask the user to report it as an issue on this skill's repo, `aaronsilinskas/ai-skills`.
  These are the skill's to fix, so they stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR**: the writes are uncommitted; suggest committing them on a branch and merging through a PR, so the change is reviewed, and the `kaizen-leak-check` hook entry checks the new files at that commit.
  List the files marked intent-to-add, and call them intent-to-add, not staged: the index holds their paths but none of their content, so `git status` lists them as new files under the changes not staged for commit.
  Give the two commands that settle them, each in a code block the user can copy, naming every one of those files in place of a placeholder: `git add -- <files>` stages them, and `git reset -- <files>` unmarks them, leaving them untracked.
  For example, after a run that marked two files:

  ```sh
  git add -- docs/agents/workflow-labels.md projects/README.md
  ```
- **Not leak-checked**: when the leak check ran, the files it did not search.
  It searches tracked files and the ones this run marked intent-to-add, so a pass covers only those, never the whole home.
  List the untracked files it skipped, as `git ls-files --others --exclude-standard --directory` prints them after the check, a folder that is wholly untracked on one line, such as the docs `/setup-matt-pocock-skills` wrote and the user hasn't committed.
  Say they were not searched, and that committing them, or marking them with `git add -N -- <files>` and rerunning this skill, brings them into the check.
  Nothing untracked: leave the bullet out.
- **Skill installs**: on a run that wrote to the home, never one the **Prerequisites** check stopped, and when any of `.agents/`, `.claude/skills/` or `skills-lock.json` is untracked (`git ls-files --others --exclude-standard -- .agents .claude/skills skills-lock.json` lists it), say what each choice means and leave it to the user:
  - committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
  - leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
- **Restart**: when this run added or changed `env.KAIZEN_HOME`, tell the user to restart the session in the home.
  A session reads its settings once, at its start, so until then `KAIZEN_HOME` keeps its old value in this session, and a `kaizen` command run outside the home's tree finds no home.

Done when the report holds every write, every in-step section, every leftover, every untracked file the leak check skipped and every skill problem of this run, and its commands name real files.
