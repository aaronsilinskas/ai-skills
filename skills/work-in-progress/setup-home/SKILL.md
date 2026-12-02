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

_To be written: the nested-home refusal, the new-home test, and the checks that gate every run (the output of `/setup-matt-pocock-skills`, GitHub, the skill sets), listed together with their fixes before the run stops._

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

The home rules are a `## Home` section, from [seeds/home-rules.md](seeds/home-rules.md), telling an agent in the home where it is, which project a request targets, and where that project's facts live.
The section is this skill's, kept equal to the seed, so the seed's opening line tells the user a home's own rules go in a section of their own.

**The file.** One file at the root holds the section; this section never creates the other:

- Only `AGENTS.md`, or only `CLAUDE.md`: that file.
- Both, and `CLAUDE.md` only imports `AGENTS.md` (every line that isn't blank is `@AGENTS.md`): `AGENTS.md`.
- Both, each with its own content, and exactly one holds a `## Home` line: that one, so a rerun asks nothing.
- Both, each with its own content, otherwise: ask the user which file, leading with the one holding the `## Agent skills` block; the summary row says the file is the user's to choose.

**The section** runs from its `## Home` line to the line before the next `## ` heading, or to the file's end.
Compare it with the seed after dropping its trailing blank lines, which belong to the gap before the next heading:

- Absent: propose the seed as a new section just before the `## Agent skills` line, with one blank line after it, and show the diff.
  When the file has no `## Agent skills` line, propose it at the file's end, after one blank line.
- Equal to the seed: in step.
- Different: propose the seed in its place, and show the diff of that section alone.
  A user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

**Write.** The seed has no placeholders: its `<path>` and `<owner>/<repo>` are part of the rules, so it is spliced in as it is, never retyped.
Every other line of the file stays as it is, the trailing blank lines of a replaced section included.
With `seeds` set as in step 6 and `file` the chosen file, add an absent section with:

```sh
awk -v seed="$seeds/home-rules.md" '
  !done && /^## Agent skills[[:space:]]*$/ { while ((getline l < seed) > 0) print l; print ""; done = 1 }
  { print }
  END { if (!done) { print ""; while ((getline l < seed) > 0) print l } }
' "$file" > "$file.tmp" && mv "$file.tmp" "$file"
```

and replace a differing one with:

```sh
awk -v seed="$seeds/home-rules.md" '
  in_home && /^## / { in_home = 0; for (; blanks > 0; blanks--) print "" }
  in_home { if ($0 ~ /^[[:space:]]*$/) blanks++; else blanks = 0; next }
  /^## Home[[:space:]]*$/ { while ((getline l < seed) > 0) print l; in_home = 1; blanks = 0; next }
  { print }
  END { for (; blanks > 0; blanks--) print "" }
' "$file" > "$file.tmp" && mv "$file.tmp" "$file"
```

Either write leaves the section equal to the seed, so a rerun finds it in step and proposes nothing for it.

## Add-project mode

_To be written: `/setup-home add <path>`, registering one more project through its page, its README link and its folder access._

## End report

_To be written: one report closing every run (**Written**, **In step**, **Left for you**, **Skill problems**, commit through a PR, **Skill installs**, restart)._
