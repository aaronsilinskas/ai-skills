---
name: auto-merge
description: "Auto-merge: after opening or pushing to a PR in a project the home's AGENTS.md auto-merge line names, place it at a risk level and turn GitHub auto-merge on or off to match. Not for merging PRs by hand."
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

1. Find the project's page: the one whose `github` matches the PR's repo, ignoring case.
2. List every changed path with `gh api --paginate repos/<github>/pulls/<PR>/files`, each file's `filename` plus its `previous_filename` for a rename.
   `gh pr view --json files` stops at 100 files, so it can miss the path that sets the level.
   The files endpoint stops at 3000 files without an error, so when `gh pr view -R <github> <PR> --json changedFiles` is over 3000, the PR is **everything else**.
3. Place the PR at a level.
4. When the line allows that level, confirm that the PR's base branch requires at least one status check: a `required_status_checks` rule in `gh api repos/<github>/rules/branches/<base>` (rulesets), or a non-empty `.protection.required_status_checks` in `gh api repos/<github>/branches/<base>` (branch protection).
   With no required check, `--auto` merges at once, so report that: the PR waits for a person.
   Otherwise turn it on with `gh pr merge -R <github> <PR> --auto` and the flag for the repo's `viewerDefaultMergeMethod` (`MERGE` is `--merge`, `SQUASH` is `--squash`, `REBASE` is `--rebase`).
   When the repo has auto-merge turned off, `--auto` fails: report the error: the PR waits for a person.
5. When the line does not allow the level, the PR waits for a person.
   If auto-merge is already on from an earlier push, turn it off with `gh pr merge -R <github> <PR> --disable-auto`.

Done when the user has the PR's level, each changed path with the `code_paths` entry it matched (or none), and whether auto-merge is on.

## Setup mode

`setup <project>` chooses the levels a project may auto-merge: read [setup.md](setup.md) and follow it.
