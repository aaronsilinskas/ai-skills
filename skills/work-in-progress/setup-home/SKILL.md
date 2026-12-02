---
name: setup-home
description: "Set up a new home, or audit an existing one: its project registry, folder access, git stash deny rule, worktrees ignore line, workflow labels and home rules; or register one more project with add <path>. Run after /setup-matt-pocock-skills."
argument-hint: "[add <path>]"
disable-model-invocation: true
---

# Setup home

Make this repo a **home**, or keep an existing home in step.

- **Home**: the git repo where agent sessions start, holding the project registry and the rules those sessions follow.
- **Project**: a GitHub repo that sessions started in the home work on, the home itself included.
- **Project registry**: the `projects/` folder in the home, one page per project.

GitHub always hosts the code: every project's repo, the home's included, is on GitHub.
The issue tracker varies, and is whatever `/setup-matt-pocock-skills` recorded in `docs/agents/issue-tracker.md`.

This is a prompt-driven skill, not a script: explore, present what you found, confirm with the user, then write.

**Modes.**

- **Set up or audit**, `/setup-home`: one path serves a new home and an existing one, and each section proposes only what the home lacks.
- **Add a project**, `/setup-home add <path>`: registers one more project, as **Add-project mode** says.

**Reruns.** Every write is idempotent: each section's in-step test is the state its own write leaves, and each write is skipped when the home already holds it.
So a rerun straight after a full run reports every section **in step**, proposes nothing and writes nothing, and a rerun after a partial run proposes only what is left.

**What it leaves alone.**
It builds on the output of `/setup-matt-pocock-skills`, which is user-invoked: when that output is missing, tell the user to run `/setup-matt-pocock-skills`, then run this skill again.
The issue tracker's setup is that skill's: this skill reads `docs/agents/issue-tracker.md` and `docs/agents/triage-labels.md` and never writes either.
It runs no `kaizen` command and writes nothing only kaizen needs, so it works the same in every home.

The seed files this skill writes from are in [seeds/](seeds/).

## Process

### 1. Choose the mode

Find the repo's root with `git rev-parse --show-toplevel`, and run every command from there.
An invocation starting `add` runs **Add-project mode**, which follows the steps below scoped to one project; any other runs the full set-up or audit.

Done when you know the mode.

### 2. Explore

Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Then read the issue tracker, once: `docs/agents/issue-tracker.md`, which the **Prerequisites** check has found.
Class it as **GitHub Issues** when it is the `/setup-matt-pocock-skills` GitHub template, the one that sends issue operations to `gh issue` (`grep -q 'gh issue' docs/agents/issue-tracker.md` succeeds), and as **other** otherwise.
Only **Workflow labels** depends on the class.

Then explore one section at a time, in the order **Sections** lists them, running each section's reads in calls of its own: the files, seeds and commands it names, and nothing another section reads.
A section's seeds are read when that section runs, so each output stays short enough to read whole.

Record what you find as a state, never as a failed command:

- Test a file's presence (`[ -f <file> ]`) before reading it, so an absent file is the state **absent**.
- A `CLAUDE.md` with no `AGENTS.md`, or both files, is a layout the sections that write them handle.
- A file the skill can't parse, such as a settings file that is not JSON, is a finding of its section, proposed for no write and left for the user.

Done when you know the tracker's class and each section's current state and what it would propose.

### 3. Send the summary

Send the **summary** as a plain message, before any question.
Its first line names the tracker found, **GitHub Issues** or **other**, so the user can correct a wrong reading before any question.
Then a table with one row per section and part under **Sections**, the **Prerequisites** aside, each marked **in step**, **missing**, **differs** or **skipped**, with a few words on what is missing or differs, or why it is skipped.
It is the user's map of the whole home, so send it on every run: a new home, an audit, and a rerun where every row is in step.

Done when the summary table has gone out in a message of its own, and no question has been asked yet.

### 4. Ask, section by section

Take the sections in the order **Sections** lists them: one section, one answer, then the next.
A section whose parts are confirmed on their own asks once per part.

- Lead each question with the recommended answer, so the user can accept it in a word.
- A section or part that is **in step** or **skipped** asks nothing: the summary reported it, so move on.
- Show the **draft** in the question, in full: each new file's proposed content, each existing file's diff, and each command the section would run, written out as it will run with its values filled in, such as each `gh label create`.
  The user confirms only what they have read, so a one-line description of a file or a command is a summary, not a draft.
  When the question tool gives an option a preview, put the draft there: Claude Code's `AskUserQuestion` shows an option's `preview` as monospace Markdown, so the recommended option's preview holds the draft.
  Otherwise send the draft in a message just before the question.

Done when every section or part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft before it is written.
Collect every section's answer first: nothing is written, and no command that changes the home or its GitHub repo runs, until every presented section is confirmed or declined.
A section the user declines stays as it is, and the end report lists it as left for them.

Done when every presented section is confirmed, as drafted or as the user edited it, or declined.

### 6. Write

Write what each confirmed section proposed, and run its commands, in the order **Sections** lists them.
Check each file's state again just before its write, so a write the home already holds is skipped.

Write each file from its seed, with only the placeholders filled, using `sed` on the seed file rather than typing the content out, so the written file can't drift from the seed.
For example, with `seeds` set to the absolute path of this skill's `seeds/` folder:

```sh
sed -e "s|<placeholder>|$value|g" "$seeds/<seed file>" > <file>
```

An edit the user made to a draft is applied to the filled file after the `sed`.

Done when every confirmed section's files are written or skipped as already held, and each of its commands has run or failed with its message recorded for the end report.

### 7. Report

Close with the **End report** section.

## Prerequisites

Before any section, settle whether the skill may run here and whether the home is new, then check every prerequisite.
Run each script below from the root.

### Nested home

A home stands apart from every other: homes never reference each other.
Refuse a repo inside another home, one where a folder above the root holds both a `projects/` folder and an `AGENTS.md` or `CLAUDE.md` with a `## Home` section.
The repo's own main checkout is no other home, so a linked worktree inside it, such as one under `.claude/worktrees/`, passes.
This prints a refusal only, never the other home's path:

```sh
main=$(cd "$(git rev-parse --git-common-dir)/.." && pwd -P)
d=$(dirname "$(pwd -P)")
found=
while [ "$d" != / ] && [ -z "$found" ]; do
  if [ "$d" != "$main" ] && [ -d "$d/projects" ]; then
    for f in AGENTS.md CLAUDE.md; do
      [ -f "$d/$f" ] && grep -q '^## Home *$' "$d/$f" && found=1
    done
  fi
  d=$(dirname "$d")
done
[ -z "$found" ] || echo "refused: this repo sits inside another home"
```

On a refusal, tell the user this repo sits inside another home, naming neither that home nor its path, and that the fix is to make the home in a repo outside every home.
Then stop: run no check or section, and write nothing.

### New home

The **home path** is the root as a home writes it into its own files: `~/<path from your user directory>` when the root is under `$HOME`, so it holds no user name, and absolute otherwise.
A **new home** is one whose `projects/` holds no page naming the root: no page, `README.md` aside, whose frontmatter `path:` is the home path or the root's absolute path.
Any other home is an existing one.
Both run the same sections, and each section proposes only what the home lacks.

This prints `new home` or `existing home`:

```sh
root=$(git rev-parse --show-toplevel)
case "$root/" in "$HOME"/*) home_path="~${root#"$HOME"}" ;; *) home_path=$root ;; esac
paths=$(find projects -maxdepth 1 -type f -name '*.md' ! -name README.md -exec awk '
  FNR == 1 && $0 != "---" { nextfile }
  FNR > 1 && $0 == "---" { nextfile }
  FNR > 1 && sub(/^path: */, "") { print; nextfile }' {} + 2>/dev/null)
if printf '%s\n' "$paths" | grep -Fxq -e "$home_path" -e "$root"; then echo "existing home"; else echo "new home"; fi
```

### Checks

Check every prerequisite, then report all the missing ones together.
The check tests presence only: it never reads a version, a lock file or a lock hash, so an upstream update or the install layout never fails it.

This skill never installs a skill.
How a home installs its skills is the home's choice: project or user scope, copied or linked, vendored with a lock file, or a plugin.
So it reports each missing set with the install the user runs.

| Prerequisite | Present when | Fix when missing |
| --- | --- | --- |
| The output of `/setup-matt-pocock-skills` | `AGENTS.md` or `CLAUDE.md` holds a `## Agent skills` block, and `docs/agents/` holds `issue-tracker.md` and `domain.md` | The user runs `/setup-matt-pocock-skills`; it ships with Matt Pocock's skills, so when that set is missing too, its row comes first |
| `gh` signed in | `gh auth status` succeeds | `gh auth login` |
| A GitHub `origin` | `git remote get-url origin` names a `github.com` repo, in SSH or HTTPS form, and `gh repo view <owner>/<repo>` reaches it | Add or fix the `origin` remote; when `gh` can't reach it, `gh auth login` with an account that can read the repo |
| Each skill set on the seed list | Its marker skill is present: the session lists it among its skills, as `<skill>` or `<plugin>:<skill>`, however it was installed; otherwise it is a folder, or a link to one, in the repo's `.claude/skills/` or `.agents/skills/`, or the user's `~/.claude/skills/` or `~/.agents/skills/` | The whole set's install from the seed list |

`triage-labels.md` is no prerequisite: `/setup-matt-pocock-skills` writes it only when the `triage` skill is installed.

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): one table row per skill set the home needs, with its marker skill and how to install the whole set.
It holds two sets: Matt Pocock's skills (marker `setup-matt-pocock-skills`) and the engineering skills of `aaronsilinskas/ai-skills` (marker `to-idea`); the user grows it by adding rows, and the check reads the markers from it.
A set is a whole: check only its marker skill, and offer only the whole set's install, never one of its skills on its own.

First read the markers from the seed list, and note each one the session lists among its skills: that set is present.
Then run this, with `seeds` set to the absolute path of this skill's `seeds/` folder and `listed` to the markers the session lists, space-separated; it looks for the other markers in the skills folders, and prints one line per missing prerequisite:

```sh
seeds=<this skill's seeds/ folder>
listed="<markers the session lists>"
block=
for f in AGENTS.md CLAUDE.md; do
  [ -f "$f" ] && grep -q '^## Agent skills' "$f" && block=1
done
mp=
[ -n "$block" ] || mp="the ## Agent skills block"
for f in issue-tracker domain; do
  [ -f "docs/agents/$f.md" ] || mp="${mp:+$mp, }docs/agents/$f.md"
done
[ -z "$mp" ] || echo "missing, from /setup-matt-pocock-skills: $mp"
auth=1
gh auth status >/dev/null 2>&1 || { auth=; echo "missing: gh signed in"; }
url=$(git remote get-url origin 2>/dev/null)
repo=$(printf '%s\n' "$url" | sed -nE 's#^(https://([^/@]+@)?|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\3#p' | sed 's#\.git$##')
if [ -z "$url" ]; then
  echo "missing: an origin remote"
elif [ -z "$repo" ]; then
  echo "missing: a GitHub origin"
elif [ -n "$auth" ]; then
  gh repo view "$repo" >/dev/null 2>&1 || echo "missing: gh can't reach the origin repo"
fi
sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$seeds/prerequisite-skills.md" | while read -r m set; do
  case " $listed " in *" $m "*) continue ;; esac
  for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    [ -d "$d/$m" ] && continue 2
  done
  echo "missing skill set: $set (no $m)"
done
```

The script parses the remote URL and never prints it, since an HTTPS remote can carry a token; never print it yourself.
With `gh` signed out it skips `gh repo view`, so the one fix, `gh auth login`, gets one row.

### Report what is missing

When anything is missing, list every missing prerequisite in one message, one row per distinct fix:

- the output of `/setup-matt-pocock-skills` is one row, naming each missing file and the block;
- `gh` signed out is one row, `gh auth login`;
- a missing or non-GitHub `origin` is one row, and `gh` unable to reach the repo another;
- each missing skill set is its own row, with its name and its install from the seed list, a command in a code block the user can copy;
- Matt Pocock's skills' row links his install docs and shows, beside the link, the command they give today for the agent running this skill: read their **Installation** section at run time, for example with `gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw'`, and give the link alone when it can't be read.

Close with an ask that names each missing set, such as "Install Matt Pocock's skills and the engineering skills, then run `/setup-matt-pocock-skills`".
Then stop: run no section and write nothing, and tell the user to run this skill again once the fixes are in.

Done when the run is refused as nested, or nothing is missing and you know whether the home is new, or the user has the full list of what is missing and its fixes and the run has stopped.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.

### Project registry

_To be written: `projects/README.md` and one page per project, the home's own included, each page's frontmatter holding `path`, `github` and `public`._

### Settings

_To be written: the rules every part of `.claude/settings.json` follows (each part confirmed on its own, edited in place, shape findings)._

#### Folder access

_To be written: `permissions.additionalDirectories` holding exactly the registered projects' folders, the home's own aside._

#### git stash deny rule

_To be written: `git stash` denied in `permissions.deny`, since every worktree of a repo shares one stash._

### `.gitignore`

_To be written: `.claude/worktrees/` ignored, so agent worktrees stay out of `git status`._

### Workflow labels

_To be written: on a GitHub Issues home, the workflow labels in its repo and `docs/agents/workflow-labels.md`; on any other tracker, **skipped**._

### Home rules

_To be written: the `## Home` section of home rules in `AGENTS.md`, or `CLAUDE.md` when the repo has only that._

## Add-project mode

_To be written: `/setup-home add <path>`, registering one more project through its page, its README link and its folder access._

## End report

_To be written: one report closing every run (**Written**, **In step**, **Left for you**, **Skill problems**, commit through a PR, **Skill installs**, restart)._
