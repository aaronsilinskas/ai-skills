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

Stub: the home marker, settings entries and `.gitignore` fill this section.

### Hook entries

Stub: the hook entries and `pre-commit install` fill this section.

### Workflow labels

Stub: the workflow labels and `workflow-labels.md` fill this section.

### Doc pointers and overlay

Stub: the issue-tracker pointer, the starter home overlay and the `## Agent skills` pointers fill this section.

### Leak check

Stub: the leak check and its proposed fixes fill this section.

### End report

Stub: the list of what was written and what was left for the user fills this section.
