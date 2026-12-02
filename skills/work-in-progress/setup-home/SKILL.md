---
name: setup-home
description: "Set up a new home, or audit an existing one: its project registry, folder access, git stash deny rule, worktrees ignore line, workflow labels, home rules and CLAUDE.md import; or register one more project with add <path>. Run after /setup-matt-pocock-skills."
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
So a rerun straight after a full run reports every section **in step**, proposes nothing and writes nothing, and its end report says "Nothing written", with the commit block of **End report** while the setup files are still uncommitted.
A rerun after a partial run, stopped partway or with parts declined, proposes only what is left, and a finding stays a finding, never a proposal, until the user fixes it.
**Add-project mode** follows the same rule: a rerun for a project it registered reports the project in step.

**What it leaves alone.**
It builds on the output of `/setup-matt-pocock-skills`, which is user-invoked: when that output is missing, tell the user to run `/setup-matt-pocock-skills`, then run this skill again.
The issue tracker's setup is that skill's: this skill reads `docs/agents/issue-tracker.md` and `docs/agents/triage-labels.md` and never writes either.
It runs no `kaizen` command and writes nothing only kaizen needs, so it works the same in every home.

The seed files this skill writes from are in [seeds/](seeds/), and the scripts it runs are in [scripts/](scripts/).
Both sit in **this skill's folder**, the base directory the harness names when it loads the skill (Claude Code's `Base directory for this skill:` line).
Run a script by its absolute path with `sh`, passing its inputs as arguments, such as `sh "<this skill's folder>/scripts/new-home.sh"`; it works the same from bash or zsh.

## Process

### 1. Choose the mode

Find the repo's root with `git rev-parse --show-toplevel`, and run every command from there.
An invocation starting `add` runs **Add-project mode**, which follows the steps below scoped to one project; any other runs the full set-up or audit.

Done when you know the mode.

### 2. Explore

Run the **Prerequisites** check first; when it stops the run, report what it found and end there.

Then class the issue tracker, `docs/agents/issue-tracker.md`: **GitHub Issues** when it is the `/setup-matt-pocock-skills` GitHub template, the one that sends issue operations to `gh issue`, and **other** otherwise.
This command is the whole read, so don't open the file.
It prints the class, and `other` when the file is absent, though the **Prerequisites** check stops such a run first:

```sh
if [ -f docs/agents/issue-tracker.md ] && grep -q 'gh issue' docs/agents/issue-tracker.md; then echo "GitHub Issues"; else echo other; fi
```

Only **Workflow labels** depends on the class.

Then explore one section at a time, in the order **Sections** lists them, running each section's reads in calls of its own: the files, seeds and commands it names, and nothing another section reads.
A section's seeds are read when that section runs, so each output stays short enough to read whole.

Record what you find as a state, never as a failed command:

- Test a file's presence (`[ -f <file> ]`) before reading it, so an absent file is the state **absent**.
- A `CLAUDE.md` with no `AGENTS.md`, an `AGENTS.md` with no `CLAUDE.md`, or both files, is a layout **Home rules** handles.
- A file the skill can't parse, such as a settings file that is not JSON, is a finding of its section, proposed for no write and listed under **Left for you**.

Read with commands macOS and Linux share: the Read tool for a whole file, `grep -n '<pattern>' <file>` to find lines, `sed -n '<first>,<last>p' <file>` for a range, and `sed -n l <file>` when trailing spaces or line endings matter.
Build every diff from the file as read in this run.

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
- A part that is in step because there is nothing for it to hold, though its file is absent, says so in its Notes, so it doesn't read as the file holding it.
  For example, **Folder access** with no `.claude/settings.json` and no project registered besides the home: "in step", with the Notes "`.claude/settings.json` is absent; no project to open yet".
  With the file present and no project besides the home, the Notes are "no project registered besides the home, so `additionalDirectories` holds none".

Send the filled summary as a message in a turn that asks no question: the turn holds no question tool call, and ends on a line saying the questions follow when the user replies.
The one exception is a summary with nothing to ask, every row in step, skipped or a finding: it ends on a line saying there is nothing to ask, and the end report of step 7 follows in the same turn.

Done when the summary has gone out in a turn of its own, with no question asked in it.

### 4. Ask, section by section

Begin only after the summary message has gone out, in an earlier turn.

Take the sections in the order **Sections** lists them.
Each question covers one section, or one part of a section whose parts are confirmed on their own, and carries that section's or part's full draft.
Batch questions: one call to the question tool may hold up to four of them, in that order, each with its own preview.
With more than four to ask, send each later batch only once the user has answered the batch before it.

- Lead each question with the recommended answer, so the user can accept it in a word.
- A section or part that is **in step** or **skipped** asks nothing: the summary reported it, so move on.
- Show the **draft** in the question, in full: each new file's proposed content, each existing file's diff, and each command the section would run, written out as it will run with its values filled in, such as each `gh label create`.
  The user confirms only what they have read, so a one-line description of a file or a command is a summary, not a draft.
  When the question tool gives an option a preview, put the draft there: Claude Code's `AskUserQuestion` shows an option's `preview` as monospace Markdown, so the recommended option's preview holds the draft.
  Otherwise send the draft in a message just before the question.
- Take each file's draft from its section's `--print` command, which writes it to stdout and leaves the home alone: show that output for a new file, or pipe it to `diff -u <file> -` for an existing one.

Done when every section or part not in step has been asked with its full draft.

### 5. Confirm

Let the user edit any draft before it is written.
Collect every section's answer first: nothing is written, and no command that changes the home or its GitHub repo runs, until every presented section is confirmed or declined.
A section or part the user declines stays as it is, and the end report lists it under **Left for you**.

Done when every presented section is confirmed, as drafted or as the user edited it, or declined.

### 6. Write

Write what each confirmed section proposed, and run its commands, in the order **Sections** lists them.
Every write goes through the command or script its section names, never a tool of your own choosing such as `jq` or an editor, so each run writes the same bytes; only an edit the user made to a draft is applied by hand.

Just before each write, test the file again by its content, not only its presence, so a write the home already holds is skipped: run its section's read again, which prints `ok` for held settings entries or workflow labels, `linked` for a held README link, and `in step` for a held registry page or README, `.gitignore` line, workflow-labels doc, `## Home` section or CLAUDE.md import.

A file the read found absent that now exists with other content, such as a half-finished earlier write, is neither skipped nor overwritten: leave it, and list it under **Left for you**.

Each script writes a file that has a seed from it, with only the placeholders filled, so the written file can't drift from the seed.
An edit the user made to a draft is applied to the file after its script writes it.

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
This prints a refusal, never the other home's path, or `ok`:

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
if [ -n "$found" ]; then echo "refused: this repo sits inside another home"; else echo ok; fi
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
sh "<this skill's folder>/scripts/new-home.sh"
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
| `python3` | `python3 -c 'import json'` succeeds; `scripts/settings.sh` reads and edits `.claude/settings.json` with it, since no JSON tool ships with both macOS and Linux | Install Python 3: on macOS, `xcode-select --install`, whose Command Line Tools also bring `git`; on Linux, the distribution's `python3` package |
| Each skill set on the seed list | Its marker skill is present: the session lists it among its skills, as `<skill>` or `<plugin>:<skill>`, however it was installed; otherwise it is a folder, or a link to one, in the repo's `.claude/skills/` or `.agents/skills/`, or the user's `~/.claude/skills/` or `~/.agents/skills/` | The whole set's install from the seed list |

`triage-labels.md` is no prerequisite: `/setup-matt-pocock-skills` writes it only when the `triage` skill is installed.

The seed list is [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md): one table row per skill set the home needs, with its marker skill and how to install the whole set.
It holds two sets: Matt Pocock's skills (marker `setup-matt-pocock-skills`) and the engineering skills of `aaronsilinskas/ai-skills` (marker `to-idea`); the user grows it by adding rows, and the check reads the markers from it.
A set is a whole: check only its marker skill, and offer only the whole set's install, never one of its skills on its own.

First read the markers from the seed list; this prints one per line:

```sh
sed -nE 's/^\| [^|]+ \| `([^`]+)` \|.*/\1/p' "<this skill's folder>/seeds/prerequisite-skills.md"
```

Then look each one up in the skills this session lists, the list of available skills in your context: each marker found there is a present set.
Then run this, with `seeds` set to the absolute path of this skill's `seeds/` folder and `listed` to the markers you found in that list, space-separated, such as `listed="setup-matt-pocock-skills to-idea"`; `listed` is empty only when the session lists none of them.
It looks for the other markers in the skills folders, and prints one line per missing prerequisite, in the order the report lists them, the skill sets first in the seed list's order, or `ok` when nothing is missing:

```sh
seeds=<this skill's seeds/ folder>
listed="<markers the session lists>"
{
sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$seeds/prerequisite-skills.md" | while read -r m set; do
  case " $listed " in *" $m "*) continue ;; esac
  for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    [ -d "$d/$m" ] && continue 2
  done
  echo "missing skill set: $set (no $m)"
done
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
python3 -c 'import json' >/dev/null 2>&1 || echo "missing: python3"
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
} | awk '{ print } END { if (NR == 0) print "ok" }'
```

The script parses the remote URL and never prints it, since an HTTPS remote can carry a token; never print it yourself.
With `gh` signed out it skips `gh repo view`, so the one fix, `gh auth login`, gets one row.

### Report what is missing

When anything is missing, list every missing prerequisite in one message, one row per distinct fix, in the order the script printed them:

- each missing skill set is its own row, with its name and its install from the seed list, a command in a code block the user can copy;
- the output of `/setup-matt-pocock-skills` is one row, naming each missing file and the block;
- `python3` missing is one row, with its install;
- `gh` signed out is one row, `gh auth login`;
- a missing or non-GitHub `origin` is one row, and `gh` unable to reach the repo another.

Matt Pocock's skills' row, first when his set is missing, shows the project-scope install from the seed list, `npx skills@latest add mattpocock/skills --skill '*'`, in a code block, with the link to his install docs.
Its `--skill '*'` takes every skill in the set, with no picker, so the marker skill comes with them.
Read his README's **Installation** section at run time; this prints that section alone:

```sh
gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw' | awk '/^## Installation/ { p = 1; print; next } p && /^## / { exit } p'
```

When it gives a different project-scope command, show that one in its place, and when it can't be read, show the seed's command and link.
A command that differs from the seed's only by flags is the same command, so show the seed's: a flag the README marks optional, such as `-a <agent>` with "omit -a to choose", or the seed's `--skill '*'`, which only skips the picker the README's command opens.
A plugin install lands at user scope, in every repo the user opens, so when his README recommends one, name it after the command only as the user-scope alternative.

Close with an ask that names each missing set, such as "Install Matt Pocock's skills and the engineering skills, then run `/setup-matt-pocock-skills`".
Then stop: run no section and write nothing, and tell the user to run this skill again once the fixes are in.

Done when the run is refused as nested, or nothing is missing and you know whether the home is new, or the user has the full list of what is missing and its fixes and the run has stopped.

## Sections

Each section reads, proposes and writes only its own files, after confirmation.

### Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys, in this order:

- `path`: the project's folder, its checkout root, in the form **New home** gives the home path: from `~` when it is under `$HOME`, absolute otherwise.
- `github`: the project's GitHub repo as `owner/repo`, GitHub's own answer from `gh repo view`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.

Other tools add keys of their own as more lines in the same block; this skill reads only its three, so a page with extra keys is in step while those three are.
A page is **readable** when its first line is `---`, a later line is `---`, every line between them is blank, a `#` comment or a `key: value` line, and it sets `path` absolute or from `~`, `github` as `owner/repo`, and `public` as `true` or `false`.
That is the format kaizen's registry parser reads, so a home this skill set up is one kaizen accepts.

**One script.** Every read, preview and write of this section goes through `scripts/registry.sh`, run from the root; its commands below each print the lines they name, and nothing else.
`<dir>` is a project's folder, the root when left out, quoted so the shell keeps a leading `~`.

- `sh "<this skill's folder>/scripts/registry.sh" facts "<dir>"` prints a project's **facts**, its page's values, as `path: `, `github: `, `public: ` and `name: ` lines: `path` in the form above, `github` and `public` from `gh repo view`, and `name`, the **page name**, the repo part of the `owner/repo` its `origin` names.
  It parses the remote URL in the pipeline that reads it and never prints it, since an HTTPS remote can carry a token.
  A folder that isn't a git checkout, an `origin` that isn't GitHub's, or a `gh repo view` that fails exits 1 and prints `registry.sh:` and the reason.
- `pages` prints one line per page, every `projects/*.md` but `README.md`, in name order, or `none`, with no `projects/` folder too.
- `page --check "<dir>"` prints the project's page state; `page --print "<dir>"` its draft; `page "<dir>"` writes it.
- `readme --check` prints the README's state; `readme --print` its draft; `readme` writes it.

**Read**, in calls of this section's own:

```sh
sh "<this skill's folder>/scripts/registry.sh" pages
sh "<this skill's folder>/scripts/registry.sh" page --check
sh "<this skill's folder>/scripts/registry.sh" readme --check
```

- `pages` classes each page: `readable: <name>: path <path>, github <github>, public <public>`, then `; the home's page` for the readable page whose `path` names the root, then GitHub's answer from `gh repo view`: `agrees with GitHub` when its `nameWithOwner` equals the page's `github`, ignoring letter case as GitHub does, and its visibility matches `public`; `differs from GitHub, which says github <owner/repo>, public <true or false>`; or `GitHub:` and gh's message when it can't reach the repo.
  An unreadable page prints `unreadable: <name>:` and what is wrong with it.
- `page --check` prints `in step: <name>` when a readable page names the root, the **home's page**; `missing: projects/<page name>.md` on a new home; or `taken: projects/<page name>.md` and the path it names, or why it is unreadable, a **taken page name**.
- `readme --check` prints `absent`; or `missing: <page name>` for each page with no link in the `## Pages` list, the lines `- [<page name>](<page name>.md)`, the home's page included while `page --check` prints `missing`; then `no page: <page name>` for each link to a page that doesn't exist; or `in step`.

**Propose**, in two parts, each with its own summary row, proposed and confirmed on its own, so the user can take one without the other:

- **Page**: when `page --check` prints `missing`, the home's page from [seeds/project-page.md](seeds/project-page.md), with its placeholders filled from the home's facts, which `page --print` prints in full.
  It is in step when `page --check` prints `in step`.
- **README link**: every page's link in the README's `## Pages` list, the page the **Page** part proposes included.
  `readme --print` prints the README as the write would leave it: with no `projects/README.md`, [seeds/registry-readme.md](seeds/registry-readme.md) holding every link, shown in full; otherwise the README with each missing link inserted among the links in name order, or a `## Pages` section holding them appended when it has none, shown as its diff, `sh "<this skill's folder>/scripts/registry.sh" readme --print | diff -u projects/README.md -`.
  It is in step when `readme --check` prints `in step`, or only `no page:` lines.

Each of these is a finding, with no write proposed, listed in the end report under **Left for you**; the summary names it in the row of the part it concerns, a `no page:` link in **README link**'s and the rest in **Page**'s:

- an `unreadable:` page, naming what is wrong with it;
- a readable page that `differs from GitHub`, naming the key and GitHub's answer, or one whose repo `gh repo view` can't reach;
- a **taken page name**: `page --check` prints `taken:`; the user renames one of the two projects;
- a `no page:` link, to a page that doesn't exist.

An existing page is never rewritten, whatever its state: the page is the user's once written.
The section is in step when both parts are and it has no finding.

**Write.** After confirmation, write each confirmed part, the page first:

```sh
sh "<this skill's folder>/scripts/registry.sh" page
sh "<this skill's folder>/scripts/registry.sh" readme
```

Each tests again before it writes, so a held write is skipped: `page` writes only while `page --check` would print `missing`, and prints `wrote: projects/<page name>.md`, or `already held:` and the page; on a taken page name it writes nothing and exits 1.
`readme` creates an absent README from its seed, then links each page that exists, so a declined page gets no link; it prints `created projects/README.md`, then `added the <page name> link` for each link, or `already held: projects/README.md`.
It creates `projects/` when absent.

Done when the README exists, a readable page names the root and every page has its link, or the user declined what is missing, and every finding is recorded for the end report.

### Settings

`.claude/settings.json` holds two parts of this skill's, **Folder access** and the **git stash deny rule**, and both follow these file rules:

- Each part is proposed and confirmed on its own.
  Show its proposal as a diff of the file, or as the file's whole content when the file is absent.
- A part the file already holds is in step and proposes nothing, so a rerun after this section's writes proposes nothing for it.
- On confirmation, edit the file in place: change only the part's entries, and keep every other key and entry, in order.
  When the file is absent, create it with two-space JSON indent and a trailing newline.
  With both parts confirmed, write them in the order below, the second editing the file the first left.
- A file that is not a JSON object, or whose `permissions` is not an object, or whose `deny` or `additionalDirectories` is not a list, is a finding: say which, propose no edit for either part, and list it in the end report under **Left for you**.
  An absent `permissions`, `deny` or `additionalDirectories` is no finding: the part that needs it adds it.

Every read and edit of the file goes through one script, run from the root, which needs `python3` (see **Prerequisites**):

```sh
sh "<this skill's folder>/scripts/settings.sh" shape
```

`shape` prints `absent`, `ok`, or `finding:` and what is wrong; on a finding, every other command of the script prints the same line, exits 3 and writes nothing.
A read prints a line per entry that is missing or extra, or the one line `ok` when its part is in step.
Each part below names its read and its edit.
An edit run with `--print` before its command writes the edited file to stdout and leaves the file alone, so the proposal's diff is that output against the file, such as `sh "<this skill's folder>/scripts/settings.sh" --print add-deny <entry> | diff -u .claude/settings.json -`; with the file absent, the output is the new file's content.
An edit keeps the file's own indent, and prints one line per value: what it added or removed, or that the file already held it.
It writes the whole file back as JSON, one entry per line, so a hand-formatted file, such as one with a list on one line, comes out reformatted; the `--print` diff shows that too, so the user sees it before confirming.

#### Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each `readable:` line that **Project registry**'s `registry.sh pages` printed, except the home's page, and of a page this run proposes.
On a new home, or one whose only page is its own, that set is empty.

The list and the registered folders compare as folders, a leading `~` expanded to `$HOME` and a trailing `/` dropped on both sides.
This read passes each registered folder as its page's `path`, quoted so the shell keeps its `~`, and passes none when the set is empty:

```sh
sh "<this skill's folder>/scripts/settings.sh" dirs "<path>" ...
```

- `missing: <folder>`, a registered folder no entry names: propose appending it, written as its page's `path` is, from `~` when it is under `$HOME`.
- An entry naming a registered folder in another form, such as absolute for a `~` path: it matches, gets no line, and stays as it is.
- `extra: <entry>`, an entry naming no registered folder, the home's root included: propose removing it, one line each, as its own option, since the user may have added it on purpose and keep it.

The part is **in step** when the read prints `ok`.
The edits, one value per folder or entry the user confirmed:

```sh
sh "<this skill's folder>/scripts/settings.sh" add-dir "<path>"
sh "<this skill's folder>/scripts/settings.sh" remove-dir "<entry>"
```

`remove-dir` takes the entry as the read printed it, exactly as the file writes it.

Done when the list holds every registered folder and nothing else, or the user declined what differs.

#### git stash deny rule

Every worktree of a repo shares one stash, so a bare `git stash pop` in one session can take another session's work.
The rule is two entries in `permissions.deny`: `"Bash(git stash*)"` and `"Bash(git -C * stash*)"`.

The part is in step when `deny` holds both, each as that exact string, so this read prints `ok`; it prints `missing: <entry>` for each one absent:

```sh
sh "<this skill's folder>/scripts/settings.sh" deny 'Bash(git stash*)' 'Bash(git -C * stash*)'
```

Otherwise propose appending each missing entry after the entries already there, leaving every other entry where it is.
The edit is the same command with `add-deny` in place of `deny`; it appends only the entries `deny` lacks.

Done when `permissions.deny` holds both entries, or the user declined the part, or the file's shape is a finding.

### `.gitignore`

Agent worktrees live in `.claude/worktrees/`, and ignoring that folder keeps them out of `git status`.

`.gitignore` ignores it when a line, its leading and trailing `/` and whitespace stripped, is `.claude/worktrees`; then this section is in step and proposes nothing.
Otherwise propose appending `.claude/worktrees/` on its own line, after a newline if the file lacks a final one, or creating `.gitignore` with that one line, and show the diff or the new file.

One script reads, previews and writes it, run from the root.
`--check` prints `in step` or `missing`; `--print` writes the file as the write would leave it to stdout, so the proposal's diff is `sh "<this skill's folder>/scripts/gitignore.sh" --print | diff -u .gitignore -`, and with the file absent the output is the new file.
After confirmation, the write appends the line or creates the file, and prints what it did:

```sh
sh "<this skill's folder>/scripts/gitignore.sh"
```

Done when `.gitignore` holds a line that ignores `.claude/worktrees`, or the user declined the section.

### Workflow labels

The home's repo holds every workflow label, as its seed has it, and `docs/agents/workflow-labels.md` lists them with the role each marks.
The label set is [seeds/workflow-labels.json](seeds/workflow-labels.json): the triage roles, `idea`, `spec` and the `wayfinder:*` labels, each with its colour and description.
`wontfix` is in it with GitHub's default colour and description, so a repo created without GitHub's default labels gets it too.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).

**Tracker gate.** The section runs only when the tracker is **GitHub Issues**.
On any other tracker it is **skipped**: it reads no label, runs no `gh label` command and reads or writes no file, and the summary marks both parts **skipped**, because the tracker is not GitHub Issues.

Two parts, each proposed and confirmed on its own: the **labels** and the **doc**.

**Triage names.** `/setup-matt-pocock-skills` lets a home rename its triage labels, so the five triage-role labels in the seed (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) take the home's names from the `Label in our tracker` column of `docs/agents/triage-labels.md`, when it exists.
Colours and descriptions always come from the seed, and the other labels keep their seed names.
The **label set** is the seed with these names applied.
This section only reads `triage-labels.md` and `issue-tracker.md`, never writing either.

**One script.** Every read, preview and write of this section goes through `scripts/labels.sh`, run from the root, which needs `python3` like `settings.sh`.
It reads the seeds and `triage-labels.md` itself, and the repo's labels with `gh label list --limit 1000 --json name,color,description`, in the repo `gh repo view` names; `-R <owner/repo>` names another.
When `gh` fails, it prints `labels.sh:` and gh's message and exits 1: record that as a finding of the part.
Names match ignoring letter case, as GitHub's do, and colours compare lowercased.

**Read the labels**, in a call of this section's own:

```sh
sh "<this skill's folder>/scripts/labels.sh" --check
```

It prints `missing: <name>` for each label in the label set the repo lacks, then `differs: <name>` for each whose colour or description is not the seed's, and `ok` when there are none.
The missing ones are the **missing set**, the differing ones the **differing set**, and the summary's Notes count each, such as "7 missing, 4 differ".

**Propose the labels.** The labels part is in step when the read prints `ok`.
Otherwise ask one question whose preview is this command's output, as it prints it:

```sh
sh "<this skill's folder>/scripts/labels.sh" --print
```

It prints a table with one row per label in the two sets, the creates first: the label, create or update, the current and seed colour, and the current and seed description, with an empty current description shown as "(empty)" and current colours lowercased, as a line below the table says.
Then each command as it will run, with every value written out, such as `gh label create idea -R acme/home --color c5def5 --description "Idea captured to revisit later"`.
The current values are this run's `gh label list`, and the names those of `triage-labels.md` as it reads now; where a label or name came from before this run is unknown, so the question leaves it unsaid.

The part is one question, never one per label, and its wording names each half it holds:

- only creates: "Create these N labels?"
- only updates: "Update these N labels to the seed's colour and description?"
- both: "Create these N labels, and update these M to the seed's colour and description?"

When the part has only creates, or only updates, the options are **Yes** (recommended) and **No**.
When it has both, the options are **Create and update** (recommended), **Create only** and **Neither**, so the update stays its own yes/no.
Labels are shared by the whole repo, so the table shows exactly what each update replaces.
On a declined update, the end report notes it once under **Left for you**, as one line naming the labels left as they are.

**Read the doc.** The doc's **draft** is the doc seed with each renamed triage label's backticked name replaced by the home's, its table padded again to fit; with no renames, the draft is the seed itself.
This prints `absent`, `in step` or `differs`, comparing the file with the draft byte for byte:

```sh
sh "<this skill's folder>/scripts/labels.sh" --doc --check
```

**Propose the doc.** The doc part is in step when the read prints `in step`.
Otherwise ask its own question, whose preview holds the draft as the file's content when the file is absent, `sh "<this skill's folder>/scripts/labels.sh" --doc --print`, or the file's diff against the draft when they differ, that command's output piped to `diff -u docs/agents/workflow-labels.md -`.

**Write the labels.** After confirmation, run the script with no flag for **Yes** or **Create and update**, or with `--create-only` for **Create only**:

```sh
sh "<this skill's folder>/scripts/labels.sh"
sh "<this skill's folder>/scripts/labels.sh" --create-only
```

It reads the labels again, runs one `gh label create` per label in the missing set and, without `--create-only`, one `gh label edit` per label in the differing set, then verifies them with exactly one more `gh label list`, since off a terminal `gh label create` and `gh label edit` print nothing on success.
`gh label create` runs without `--force`, which would overwrite an existing label, so a label changes only through a confirmed edit.
It prints `created: <name>` or `updated: <name>` for each label the list shows as the seed has it, `failed: <command>: <gh's message>` for a command that failed, and `not verified: <name>: <what the list shows>` for a label the list shows wrong; it carries on past a failure, and a held part prints `ok`.
Record each `failed:` and `not verified:` line as a failed command for the end report.

**Write the doc.** After confirmation, run `--doc --check` again, then write the draft, which prints `wrote: docs/agents/workflow-labels.md`, or `already held: docs/agents/workflow-labels.md` when the file already equals it:

```sh
sh "<this skill's folder>/scripts/labels.sh" --doc
```

A doc the read found absent that the check now finds `differs` is left as step 6 says.

A rerun after these writes reads `ok` for the labels and `in step` for the doc, so it proposes nothing for this section.

Done when the section is skipped on a tracker other than GitHub Issues, or when every label in the label set exists in the repo, each differing label is updated or its update declined, as the script's verifying list shows, and `docs/agents/workflow-labels.md` equals its draft or its part was declined.

### Home rules

The home rules are a `## Home` section, from [seeds/home-rules.md](seeds/home-rules.md), telling an agent in the home where it is, which project a request targets, and where that project's facts live.
The section is this skill's, kept equal to the seed, so the seed's opening line tells the user a home's own rules go in a section of their own.

Two parts, each with its own summary row, proposed and confirmed on its own: the **`## Home` section** and the **CLAUDE.md import**.

**Read**, in calls of this section's own.
First the layout, which prints one line per file: `absent`, or `present`, then whether it holds a `## Home` line, and whether `CLAUDE.md` only imports `AGENTS.md`:

```sh
for f in AGENTS.md CLAUDE.md; do
  if [ ! -f "$f" ]; then echo "$f: absent"; continue; fi
  s="$f: present"
  grep -q '^## Home[[:space:]]*$' "$f" && s="$s, holds ## Home"
  if [ "$f" = CLAUDE.md ] && grep -q '^[[:space:]]*@AGENTS\.md[[:space:]]*$' "$f" &&
    ! grep -qv -e '^[[:space:]]*$' -e '^[[:space:]]*@AGENTS\.md[[:space:]]*$' "$f"; then
    s="$s, only imports AGENTS.md"
  fi
  echo "$s"
done
```

From it, pick the section's file as **`## Home` section** says, then run both parts' checks, `home-rules.sh --check <file>` and `claude-import.sh --check`.
When both print `in step`, the read is done: skip the whole-file reads below, since neither part proposes anything.
Otherwise, or when the file is the user's to choose, read each present file whole from disk with `cat`, and the seed; the diff you show comes from what this read printed.
To see trailing spaces or line endings, `sed -n l <file>` shows them on macOS and Linux alike.

#### `## Home` section

**The file.** One file at the root holds the section; this section never creates the other:

- Only `AGENTS.md`, or only `CLAUDE.md`: that file.
- Both, and `CLAUDE.md` only imports `AGENTS.md` (every line that isn't blank is `@AGENTS.md`): `AGENTS.md`.
- Both, each with its own content, and exactly one holds a `## Home` line: that one, so a rerun asks nothing.
- Both, each with its own content, otherwise: ask the user which file, leading with the one holding the `## Agent skills` block; the summary row says the file is the user's to choose.

**The section** runs from its `## Home` line to the line before the next `## ` heading, or to the file's end.
Compare it with the seed after dropping its trailing blank lines, which belong to the gap before the next heading.
This prints the section's state, `absent`, `in step` or `differs`, from that comparison, so the test is never made by eye:

```sh
sh "<this skill's folder>/scripts/home-rules.sh" --check <AGENTS.md or CLAUDE.md>
```

The proposal's diff, for `absent` and `differs` alike, is what the write would do, which `--print` writes to stdout and leaves the file alone:

```sh
sh "<this skill's folder>/scripts/home-rules.sh" --print <AGENTS.md or CLAUDE.md> | diff -u <AGENTS.md or CLAUDE.md> -
```

- `absent`: propose the seed as a new section just before the `## Agent skills` line, with one blank line after it, and show the diff.
  When the file has no `## Agent skills` line, propose it at the file's end, after one blank line.
- `in step`: equal to the seed, so nothing is proposed.
- `differs`: propose the seed in its place, and show the diff of that section alone.
  A user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

**Write.** The seed has no placeholders, so it is spliced in as it is, never retyped.
Every other line of the file stays as it is, the trailing blank lines of a replaced section included.
This script adds an absent section, or replaces a differing one, and prints which it did; pass it the chosen file:

```sh
sh "<this skill's folder>/scripts/home-rules.sh" <AGENTS.md or CLAUDE.md>
```

Either write leaves the section equal to the seed, so a rerun finds it in step and proposes nothing for it.

#### CLAUDE.md import

Claude Code loads `CLAUDE.md` and never `AGENTS.md` on its own, so in a home with `AGENTS.md` a Claude session gets the home rules and the `## Agent skills` block only when `CLAUDE.md` imports `AGENTS.md`.
The import is a line `@AGENTS.md` in `CLAUDE.md`.

The part is **in step** when `AGENTS.md` is absent, or `CLAUDE.md` has a line that is `@AGENTS.md` or `@./AGENTS.md`, whitespace aside.
Otherwise propose it, asked like every part and written only on a yes:

- `AGENTS.md` and no `CLAUDE.md`: create `CLAUDE.md` holding the one line `@AGENTS.md`, shown as the new file.
- Both, with no import in `CLAUDE.md`: add `@AGENTS.md` as `CLAUDE.md`'s first line, then one blank line, above its content, shown as the diff.

One script reads, previews and writes the import, run from the root.
`--check` prints `in step` or `missing`; `--print` writes `CLAUDE.md` as the write would leave it to stdout, so the proposal's diff is `sh "<this skill's folder>/scripts/claude-import.sh" --print | diff -u CLAUDE.md -`, and with `CLAUDE.md` absent the output is the new file.

**Write.** After confirmation, the script creates the file or adds the line, and prints what it did:

```sh
sh "<this skill's folder>/scripts/claude-import.sh"
```

Either write leaves the import in place, so a rerun finds the part in step.
Adding the import leaves the **`## Home` section** part's choice of file as it was, so the two parts agree in either order.

Done when the `## Home` section equals the seed and the import is in place or not needed, or the user declined what differs.

## Add-project mode

`/setup-home add <path>` registers one more project: its page, its link in `projects/README.md` and its **Folder access** entry.
It runs the **Process** steps, scoped to those three parts, and writes them as **Project registry** and **Settings** say; this section adds only what is particular to one project.

**Before exploring.**

1. Run the **Prerequisites** check, as in a full run.
2. With no path after `add`, ask the user for the project's folder.
3. A home with no registry yet, where `[ -f projects/README.md ] && echo present || echo absent` prints `absent` or the **New home** check prints `new home`, can't take a project: tell the user to run `/setup-home` first, and stop.

**Refusals.** Each of these ends the run with the reason, and writes nothing:

- a path that isn't a git checkout's root;
- the home's own root, or any other checkout of the home's repo;
- a path inside the home;
- a checkout whose `origin` is not a GitHub repo `gh` reaches.

This prints the first three; run it from the root, with `dir` set to the path as given, quoted so the shell keeps a leading `~`:

```sh
dir="<the path>"
case "$dir" in "~") dir=$HOME ;; "~/"*) dir="$HOME/${dir#"~/"}" ;; esac
home_git=$(cd "$(git rev-parse --git-common-dir)" && pwd -P)
main=$(dirname "$home_git")
root=$(pwd -P)
if ! real=$(cd "$dir" 2>/dev/null && pwd -P) || ! top=$(git -C "$real" rev-parse --show-toplevel 2>/dev/null); then
  echo "refused: not a git checkout"
elif [ "$real" != "$(cd "$top" && pwd -P)" ]; then
  echo "refused: not its checkout's root"
elif [ "$(cd "$real" && cd "$(git rev-parse --git-common-dir)" && pwd -P)" = "$home_git" ]; then
  echo "refused: the home's own repo"
else
  case "$real/" in
    "$root"/* | "$main"/*) echo "refused: inside the home" ;;
    *) echo "ok" ;;
  esac
fi
```

Then read the project's facts, passing the path as given, quoted so the shell keeps a leading `~`:

```sh
sh "<this skill's folder>/scripts/registry.sh" facts "<the path>"
```

An exit 1, an `origin` that isn't GitHub's or a `gh repo view` that fails, is the fourth refusal, with the reason it printed.

**Explore** only the three parts, not the other sections, and skip reading the issue tracker: no part here depends on it.

- The **project's page** is the readable page whose `path` names the project's folder.
  `sh "<this skill's folder>/scripts/registry.sh" page --check "<the path>"` prints `in step: <name>` for it, `missing: projects/<page name>.md` when there is none, or `taken:` for a **taken page name**.
- Its **README link**: `sh "<this skill's folder>/scripts/registry-link.sh" --check <name>` prints `linked` or `missing`, with the name `page --check` printed when in step, and the facts' `name` otherwise.
- **Registered**: the project's page exists, the README links it, and `permissions.additionalDirectories` names its folder.
  A registered project is **in step**: say so, and write nothing.
- A taken page name is a finding with no write, as **Project registry** lists it; the run writes nothing for this project.
- Otherwise each part missing is proposed, each in its own question with its draft: the **Page**, from [seeds/project-page.md](seeds/project-page.md), which `registry.sh page --print "<the path>"` prints; its **README link** line, whose diff is `sh "<this skill's folder>/scripts/registry-link.sh" --print <name> | diff -u projects/README.md -`; and its folder's entry appended to `permissions.additionalDirectories` for **Folder access**, or the settings file's shape as a finding.
  As in a full run, the link is written only when the page exists or its part was confirmed.
- **Folder access** reads only this project's folder: pass `settings.sh dirs` the facts' `path`, which a new page writes, and which names the same folder as an existing page's `path`, since folders compare in any form.
  Ignore every `extra:` line, which names another project's entry, the full run's to audit.
  The folder is held when the read prints no `missing:` line.

The **summary**'s first line, in place of the tracker line, is `Project: <github> at <path>`, with the project's `github` and its `path` as its page writes it, such as `Project: acme/widgets at ~/<folder>`.
Its table has one row per part: Project registry's **Page** and **README link**, and Settings' **Folder access**.
The project's page agreeing with GitHub, and every other page and settings entry, are the full run's to audit: the summary leaves them out, and this mode proposes no change to them.

**Write** each confirmed part in this order, each command printing what it did as **Project registry** and **Settings** say:

```sh
sh "<this skill's folder>/scripts/registry.sh" page "<the path>"
sh "<this skill's folder>/scripts/registry-link.sh" <name>
sh "<this skill's folder>/scripts/settings.sh" add-dir "<path>"
```

`<path>` is the facts' `path`.

**The project's repo is read only.** This mode runs only `git -C <folder>` reads and `gh repo view` against it: it writes no file there and creates no label, since a project's own setup belongs to that project.

Done when the run is refused or stopped with its reason, or each of the three parts is in step, written, declined, or a finding recorded for the end report.

## End report

Close every run with one report.
A run that ends early reports only why: the **Prerequisites** check's list of fixes when it stopped the run, the refusal when the home is nested, and the reason when **Add-project mode** refused or stopped.
Otherwise the report holds the parts below, in this order; leave out a part with nothing in it, except **Written**, which says "Nothing written" on a run that wrote nothing.

- **Written**: each file created or changed and each command run, such as a `gh label create`, under its section.
- **In step**: the sections and parts with nothing to change, by the names **Sections** gives them, one line for all of them; in **Add-project mode**, the project's parts that were already in step.
  The **Prerequisites** check is a gate, not a section, so it has no entry.
  A skipped **Workflow labels** goes here too, saying the tracker is not GitHub Issues.
- **Left for you**: each part the user declined, and each finding no section fixed, with the action that fixes it: the page to repair and what is wrong with it, the page key to set to GitHub's answer, the page name to settle by renaming one of two projects, the link with no page to remove, the settings file to fix by hand, the labels whose update was declined, in one line, and each `gh label` command that failed, with gh's message.
  A declined part comes back as a proposal when the user runs `/setup-home` again.
- **Skill problems**: each fault of this skill met during the run, such as one of its scripts failing or printing a wrong result, a command it built wrong, or an instruction that didn't fit the home.
  Say what happened and how the run worked around it, and ask the user to report it as an issue on `aaronsilinskas/ai-skills`.
  These are the skill's to fix, so they stay out of **Left for you**, which holds only the home's own leftovers.
- **Commit through a PR**: whenever any of the home's **setup files** is uncommitted or untracked, so on a run that wrote nothing too, such as a rerun after a full run that was never committed.
  The setup files are the ones this skill writes and the output of `/setup-matt-pocock-skills`, its `## Agent skills` block and its `docs/agents/` files; this command lists the pending ones:

  ```sh
  git status --porcelain --untracked-files=all -- projects .claude/settings.json .gitignore AGENTS.md CLAUDE.md docs/agents
  ```

  Suggest committing them on a branch and merging through a PR, so the change is reviewed, with one code block the user can copy that runs from the new branch to the open PR, naming every file that command lists in place of a placeholder.
  When it lists files of `/setup-matt-pocock-skills`, such as an untracked `docs/agents/issue-tracker.md`, the block stages them too: say so, and say why, which is that they belong to the home, since every session started in it reads them.
  In **Add-project mode** the block stages every pending setup file too, not only the project's page, the README and the settings file: say so, and say why, which is that the home's setup is committed as one change, and a setup file left out stays pending and comes back in the next run's commit block.
  For example, after a first run that wrote the registry and the labels doc, in a home where that skill's docs are untracked too:

  ```sh
  git switch -c setup-home
  git add -- projects/README.md projects/<page name>.md docs/agents/workflow-labels.md docs/agents/issue-tracker.md docs/agents/domain.md
  git commit -m "Set up the home"
  git push -u origin HEAD
  gh pr create --fill
  ```

  On a branch other than the default one, leave out the `git switch`; this prints which, from the current branch and the repo's default one:

  ```sh
  branch=$(git branch --show-current)
  default=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name)
  if [ -n "$branch" ] && [ "$branch" != "$default" ]; then echo "leave out the git switch: on $branch"; else echo "keep the git switch: on ${branch:-a detached HEAD}"; fi
  ```
  In **Add-project mode**, the branch and message name the project, such as `git switch -c register-<page name>` and `git commit -m "Register <page name>"`.
- **Skill installs**: whenever the report gives **Commit through a PR**, and when any of `.agents/`, `.claude/skills/` or `skills-lock.json` is untracked, say what each choice means and leave it to the user.
  This lists each untracked one, a folder on one line rather than file by file:

  ```sh
  git ls-files --others --exclude-standard --directory -- .agents .claude/skills skills-lock.json
  ```

  - committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
  - leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
    When this skill is installed in the home's `.claude/skills/`, ignoring that folder keeps this skill's own copy out of the home too, so each clone installs it before running `/setup-home`.
- **Restart**: when the run changed `.claude/settings.json`, tell the user that the new folder access and deny rule apply from the next session started in the home, since a session reads its settings once, at its start.

Done when the report holds every write, every in-step section or part, every leftover and every skill problem of this run, and its commands name real files.
