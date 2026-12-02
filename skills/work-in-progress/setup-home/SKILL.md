---
name: setup-home
description: "Set up a new kaizen home, or audit an existing one: its home marker, settings entries, hook entries, workflow labels and agent-doc pointers. Run after /setup-matt-pocock-skills."
disable-model-invocation: true
---

# Setup Home

Make this repo a kaizen **home**, or keep an existing home in step.
The terms (**home**, **home marker**, **hook entry**, **workflow labels**, **home overlay**, **sidecar skill**, **leak check**) are kaizen's, as its glossary defines them.

This is a prompt-driven skill, not a script: explore, present what you found, confirm with the user, then write.
Every write is idempotent, so a rerun straight after a full run proposes nothing, and a rerun after a partial one proposes only what is left.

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

Read the whole home before you say anything: every file and command output each section under **Sections** reads, in one pass.
Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Done when you know each section's current state and what it would propose.

### 3. Present findings and ask

Summarise what is present and what is missing.
Then take the sections in the order **Sections** lists them: one section, one answer, then the next.

- Lead each section with the recommended answer, so the user can accept it in a word.
- Report a section with nothing to change as **in step**, in one line, and move on without asking.
- Show each file's proposed content, or for a file that exists, its diff.
- Name each command the section would run, such as a label create or `pre-commit install`.

### 4. Confirm

Let the user edit any draft before it is written.
Nothing is written, and no command that changes the home or its repo runs, before the user confirms that section.
A section the user declines stays as it is, and the end report lists it as left for them.

### 5. Write

Write what each confirmed section proposed, and run its commands.
Check each file's state again just before its write, so a write the home already holds is skipped.

### 6. Report

Close with the **End report** section.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.

### Prerequisites

Check every prerequisite before any other section, then report all the missing ones together.
The check tests presence only: it never reads a version, a lock file or a lock hash, so an upstream update or the install layout never fails it.

| Prerequisite | Present when | Fix when missing |
| --- | --- | --- |
| `kaizen` | `command -v kaizen` finds it | `uv tool install kaizen-kit` |
| The output of `/setup-matt-pocock-skills` | `AGENTS.md` or `CLAUDE.md` holds a `## Agent skills` block, and `docs/agents/` holds `issue-tracker.md`, `triage-labels.md` and `domain.md` | The user runs `/setup-matt-pocock-skills` |
| A GitHub `origin` | `git remote get-url origin` names a `github.com` repo, and `gh repo view <owner>/<repo>` reaches it | Add or fix the `origin` remote; when `gh` can't reach it, `gh auth login` with an account that can read the repo |
| Each skill on the seed list | `.claude/skills/<skill>` or `.agents/skills/<skill>` is a folder, or a link to one | The fix the seed list gives for that skill |

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): each skill the home needs, with its install command.
It starts with `kaizen-workflows` and `to-idea`, and the user grows it.

Run this from the root, with the seed list's skill names after `in`; it prints one line per missing prerequisite:

```sh
command -v kaizen >/dev/null || echo "missing: kaizen on the PATH"
grep -qs '^## Agent skills' AGENTS.md CLAUDE.md || echo "missing: the ## Agent skills block"
for f in issue-tracker triage-labels domain; do
  [ -f "docs/agents/$f.md" ] || echo "missing: docs/agents/$f.md"
done
url=$(git remote get-url origin 2>/dev/null)
repo=$(printf '%s\n' "$url" | sed -nE 's#^(https://|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\2#p' | sed 's/\.git$//')
if [ -z "$url" ]; then
  echo "missing: an origin remote"
elif [ -z "$repo" ]; then
  echo "missing: a GitHub origin"
else
  gh repo view "$repo" >/dev/null 2>&1 || echo "missing: gh can't reach the origin repo"
fi
for s in kaizen-workflows to-idea; do
  [ -d ".claude/skills/$s" ] || [ -d ".agents/skills/$s" ] || echo "missing skill: $s"
done
```

When anything is missing, list every missing prerequisite with its fix from the table, in one message.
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

After writing it, run `kaizen project leak-check` from the root, which reads the marker before anything else.

- A refusal naming `kaizen.toml` is a finding: the marker is not well formed.
  Show the refusal and propose the fix it names.
- Any other result means the marker parsed.
  A refusal about the `projects/` folder, or about the home not being a registered project, belongs to the registry, which this section does not write; leave it to the **Leak check** section and the end report.

Done when the marker exists and its leak check shows no refusal naming `kaizen.toml`, or the user declined the marker.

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

The home's repo holds every workflow label, and `docs/agents/workflow-labels.md` lists them with the role each marks.
The label set is [seeds/workflow-labels.json](seeds/workflow-labels.json), kaizen's default set, which `kaizen project labels` and `kaizen issue publish`'s label check also use.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).
This section never touches `triage-labels.md`, which keeps its mapping of the triage roles.

**Read.** Take the repo from `origin` with `gh repo view --json nameWithOwner -q .nameWithOwner`, then list its labels:

```sh
gh label list -R <owner/repo> --limit 1000 --json name,color,description
```

Compare each seed label with the label of the same name, colours lowercased:

- **missing**: no label of that name;
- **differs**: the colour or description is not the seed's;
- **in step**: both match.

Read `docs/agents/workflow-labels.md` and compare it with the seed, byte for byte.

**Propose.**

- For each missing label, the command that creates it from the seed:
  `gh label create <name> -R <owner/repo> --color <color> --description "<description>"`.
- Each label that differs, with its colour and description beside the seed's, as a report only.
  Labels are shared by the whole repo, so the user edits these by hand if they want them changed.
- The seed as `workflow-labels.md`'s content when the file is missing, or its diff against the file when they differ.
  On an existing home that file is a frozen copy from kaizen's last sync, and the diff shows how it moves to the seed.

Report the section **in step** when no label is missing and the file matches the seed; a label that differs is still reported, without asking.

**Write.** After confirmation, run each create command, then write the file from the seed.
Never pass `--force` to `gh label create`: it edits a label already there.
When a create fails, report it with gh's message and carry on with the rest.

Done when every seed label exists in the repo, `docs/agents/workflow-labels.md` matches its seed, and each label that differs has been reported.

### Doc pointers and overlay

Three parts, each proposed and confirmed on its own: the issue-tracker pointer, the starter home overlay and the `## Agent skills` pointers.
They point the home's agent docs at the `kaizen-workflows` skill, which carries the workflow rules, so this section writes no workflow doc into `docs/agents/`: no `workflows.md`, `implement.md`, `implement-spec.md`, `issue-conventions.md` or `pre-commit-hooks.md`.
A part the home already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.

#### Issue-tracker pointer

`docs/agents/issue-tracker.md` is written by `/setup-matt-pocock-skills`; this part adds one section to it, [seeds/issue-tracker-pointer.md](seeds/issue-tracker-pointer.md), and changes nothing else in the file.

- The file holds a line equal to the seed's heading: in step, whatever the section's body says.
- The heading is absent, as after a rerun of `/setup-matt-pocock-skills`: propose inserting the seed, followed by a blank line, just before the file's first `## ` heading, or at its end when it has none, and show the diff.

Leave `triage-labels.md` as it is.

#### Home overlay

`docs/agents/home-overlay.md` is the home's own file.

- The file exists: in step.
  Its rules are the home's, so this part never rewrites them.
- The file is absent: propose [seeds/home-overlay.md](seeds/home-overlay.md) with `<owner>/<repo>` replaced by the home's GitHub repo from `origin`, as **Home marker and settings** reads it, and show the filled file in full.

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

**Write.** After each part's confirmation, make its edit, checking just before it that the heading is still absent or the file still missing.

Done when `issue-tracker.md` holds the pointer's heading, `home-overlay.md` exists, and the `## Agent skills` block holds the seed's subsection, or the user declined what is missing.

### Leak check

Stub: the leak check and its proposed fixes fill this section.

### End report

Stub: the list of what was written and what was left for the user fills this section.
