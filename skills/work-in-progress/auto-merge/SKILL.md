---
name: auto-merge
description: "Place a just-opened PR at a risk level (docs only, or everything else) and turn on GitHub auto-merge when the home allows that level. Use right after opening or pushing to a PR in a project the home's AGENTS.md auto-merge line names, or to choose a project's levels with setup <project>. Not for merging PRs by hand."
argument-hint: "[setup <project>]"
---

# Auto-merge

Decide by **risk level** whether a PR may merge itself once its checks pass, in a home where agent sessions start.

- **Home**: the repo where sessions start, with a project registry in `projects/`, one page per project, as `/setup-home` makes it.
- **`code_paths`**: the page key listing, comma-separated, the paths a docs change may not touch, relative to the repo's root. An entry ending in `/` covers a folder, any other names one file, and `*`, `?` and `**` make a glob. `code_paths: ,` declares a project with no code.
- **The line**: one line in the home's `AGENTS.md` turns this skill on and records which levels each project may auto-merge, such as:

  ```markdown
  - **Auto-merge.** After opening a PR in a project named here, or pushing to one, call the Skill tool with "auto-merge" for its PR mode. Levels that may auto-merge: widgets: docs only; tools: none.
  ```

  With no line, or a project it doesn't name, nothing auto-merges.

## Risk levels

Lowest risk first:

1. **docs only**: every changed path is outside the page's `code_paths`.
2. **everything else**: a changed path is under `code_paths`, or the page has no usable `code_paths`: the key is missing, empty, or holds an entry you can't read.

Fail closed: when you can't tell, the PR is **everything else**.
A renamed file counts by its old path and its new one.
When a path looks riskier than its level, such as a docs-only PR that edits a file which builds or ships the project, say so and ask the user before turning auto-merge on.

## PR mode

Run it after opening a PR in a project the line names, and again after every later push to it: a push can add a path under `code_paths` while auto-merge stays on.

1. Find the project's page: the one whose `github` is the PR's repo.
2. List every changed path with `gh api --paginate repos/<github>/pulls/<PR>/files`, each file's `filename` plus its `previous_filename` for a rename.
   `gh pr view --json files` stops at 100 files, so it can miss the path that sets the level.
3. Place the PR at a level.
4. When the line allows that level, confirm that the PR's base branch requires at least one status check: a `required_status_checks` rule in `gh api repos/<github>/rules/branches/<base>` (rulesets), or a non-empty `.protection.required_status_checks` in `gh api repos/<github>/branches/<base>` (branch protection).
   With no required check, `--auto` merges at once, so report that and leave auto-merge off.
   Otherwise turn it on with `gh pr merge -R <github> <PR> --auto` and the flag for the repo's `viewerDefaultMergeMethod` (`MERGE` is `--merge`, `SQUASH` is `--squash`, `REBASE` is `--rebase`).
5. When the line does not allow the level, the PR waits for a person.
   If auto-merge is already on from an earlier push, turn it off with `gh pr merge -R <github> <PR> --disable-auto`.

Done when the user has the PR's level, each changed path with the `code_paths` entry it matched (or none), and whether auto-merge is on.

## Setup mode

`setup <project>` chooses the levels a project may auto-merge.
Show each draft and write each part only after the user confirms it.

1. **Scan.** List the project's tracked files with `git -C <path> ls-files`, and show them sorted into the levels, by top-level folder and root file.
2. **`code_paths`**, only when the page lacks it.
   Draft it from the checkout's top-level tracked folders and root files: keep every one that holds code or builds, configures or ships the project, and leave out the ones that hold only docs, notes and images.
   Show the page's diff, and on confirmation add the line before the frontmatter's closing `---`.
   When the user declines, write nothing: every PR in the project stays at **everything else**.
3. **Levels.** Ask which levels may auto-merge in this project, recommending **docs only**; `none` records a project that may auto-merge nothing.
   Show the line's diff, and on confirmation set this project's entry, keeping every other project's.
   A new line goes just before the `## Home` heading, or at the end of `AGENTS.md`.
   When `AGENTS.md` holds more than one auto-merge line, or one you can't read, ask the user to fix it by hand first.
4. **Report** each file written and each part declined; the home's changes go in through the home's own commit flow.
