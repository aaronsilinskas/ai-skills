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

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys, in this order:

- `path`: the project's folder, its checkout root, written `~/<rest>` when it is under `$HOME`, so no page holds the user name, and absolute otherwise.
- `github`: the project's GitHub repo as `owner/repo`, GitHub's own answer from `gh repo view`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.

Other tools add keys of their own as more lines in the same block; this skill reads only its three, so a page with extra keys is in step while those three are.
A page is **readable** when its first line is `---`, a later line is `---`, every line between them is blank, a `#` comment or a `key: value` line, and it sets `path`, `github` as `owner/repo`, and `public` as `true` or `false`.
That is the format kaizen's registry parser reads, so a home this skill set up is one kaizen accepts.

**A project's facts**, read from its checkout `<dir>` (the root, for the home):

- Its `path`: `git -C <dir> rev-parse --show-toplevel`, then written from `~` as above.
- Its GitHub repo, parsed from `origin` in the same pipeline that reads it, so the URL is never printed: an HTTPS remote can carry a token.

  ```sh
  git -C <dir> remote get-url origin | sed -nE 's#/$##; s#\.git$##; s#^(git@github\.com:|ssh://git@github\.com(:[0-9]+)?/|https://([^@/]+@)?github\.com/)([^/]+/[^/]+)$#\4#p'
  ```

  It prints `owner/repo`, or nothing for a remote that isn't GitHub's.
  The **page name** is its repo part, after the `/`.
- Its `github` and `public`: `gh repo view <owner>/<repo> --json nameWithOwner,visibility -q '.nameWithOwner + " " + .visibility'`, with the `owner/repo` from `origin`.

**Read.**

- `projects/README.md`, or its absence, and the page links in its `## Pages` list, the lines `- [<page name>](<page name>.md)`.
- Each page, every `projects/*.md` but `README.md`: its frontmatter only, so the output stays short, such as with `awk 'NR > 1 && /^---$/ { exit } { print }' <page>`.
  Class it readable or not, and name what is wrong with an unreadable one.
- For each readable page, `gh repo view <its github> --json nameWithOwner,visibility`, as above.
  The page **agrees** with GitHub when `nameWithOwner` equals its `github`, ignoring letter case as GitHub does, and its `public` matches the visibility.
- The home's facts, as above.
- The **home's page**: the readable page whose `path` names the root, once a leading `~` is expanded to `$HOME`.
  A new home has none.

**Propose**, as one draft for the section:

- No `projects/README.md`: [seeds/registry-readme.md](seeds/registry-readme.md) as the README, with `<name>` replaced by the home's page name, shown in full.
- No home's page, and `projects/<page name>.md` absent: [seeds/project-page.md](seeds/project-page.md) as that page, with `<path>`, `<github>`, `<public>` and `<name>` filled from the home's facts, shown in full.
- A page with no link in the `## Pages` list, one this run proposes included: the link line, inserted among the links in name order, shown as a diff of the README.
  With no `## Pages` heading, the diff appends a `## Pages` section holding the links at the README's end.

Each of these is a finding, with no write proposed, listed in the end report as left for the user:

- an unreadable page, naming what is wrong with it;
- a readable page that doesn't agree with GitHub, naming the key and GitHub's answer, or one whose repo `gh repo view` can't reach;
- a **taken page name**: no page names the root, but `projects/<page name>.md` exists and names another path; the user renames one of the two projects;
- a link in `## Pages` to a page that doesn't exist.

An existing page is never rewritten, whatever its state: the page is the user's once written.
The section is **in step** when the README exists, a readable page names the root, every page agrees with GitHub, and every page has its link.

**Write.** After confirmation, `mkdir -p projects`, then write the README, then the page, checking just before each write that the file is still absent.
Set `page_path` with its `~` quoted, as `page_path="~/<rest>"`, so the shell keeps the `~`; zsh ties a variable called `path` to `PATH`, hence the longer name:

```sh
sed -e "s|<name>|$name|g" "$seeds/registry-readme.md" > projects/README.md
sed -e "s|<path>|$page_path|g" -e "s|<github>|$github|g" -e "s|<public>|$public|g" -e "s|<name>|$name|g" "$seeds/project-page.md" > "projects/$name.md"
```

Then add each missing link to the README in place, as its diff showed.

Done when the README exists, a readable page names the root and every page has its link, or the user declined what is missing, and every finding is recorded for the end report.

### Settings

_To be written: the rules every part of `.claude/settings.json` follows (each part confirmed on its own, edited in place, shape findings)._

#### Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each readable page in `projects/`, one this run proposes included, except the home's page.
On a new home, or one whose only page is its own, that set is empty.

Read the list from `.claude/settings.json`, as the **Settings** rules say, and compare it with the registered folders as folders: expand a leading `~` to `$HOME` and drop a trailing `/` on both sides first.

- A registered folder no entry names: propose appending it, written as its page's `path` is, from `~` when it is under `$HOME`.
- An entry naming a registered folder in another form, such as absolute for a `~` path: it matches, and stays as it is.
- An entry naming no registered folder, the home's root included: propose removing it, one line each, as its own option, since the user may have added it on purpose and keep it.

The part is **in step** when every registered folder has an entry and every entry names one.

Done when the list holds every registered folder and nothing else, or the user declined what differs.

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
