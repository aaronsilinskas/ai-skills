---
name: auto-merge
description: "Place a PR at a risk level and turn on its auto-merge when the home allows that level. Use only when the home's AGENTS.md says to, after opening a PR, or with setup <project> to choose a project's levels."
argument-hint: "[setup <project>]"
---

# Auto-merge

Decide by **risk level** whether a PR may merge itself once its checks pass, in a home where agent sessions start.

- **Home**: the repo where sessions start, with a project registry in `projects/`, one page per project, as `/setup-home` makes it.
- **`code_paths`**: the page key listing, comma-separated, the paths a docs change may not touch, relative to the repo's root. An entry ending in `/` covers a folder, any other names one file, and `*`, `?` and `**` make a glob. `code_paths: ,` declares a project with no code.
- **The line**: one line in the home's `AGENTS.md` turns this skill on and records which levels each project may auto-merge, such as:

  ```markdown
  - **Auto-merge.** After opening a PR in a project named here, call the Skill tool with "auto-merge" for its PR mode. Levels that may auto-merge: widgets: docs only; tools: none.
  ```

  With no line, or a project it doesn't name, nothing auto-merges.

## Risk levels

Lowest risk first:

1. **docs only**: every changed path is outside the page's `code_paths`.
2. **everything else**: a changed path is under `code_paths`, or the page has no usable `code_paths`.

Fail closed: when you can't tell, the PR is **everything else**.
A renamed file counts by its old path and its new one.
When a path looks riskier than its level, such as a docs-only PR that edits a file which builds or ships the project, say so and ask the user before turning auto-merge on.

## PR mode

After opening a PR in a project the line names:

1. Find the project's page: the one whose `github` is the PR's repo.
2. List the PR's changed paths with `gh pr view <PR> -R <github> --json files`, and the old path of each rename from `gh pr diff <PR> -R <github>` (its `rename from` lines).
3. Place the PR at a level, and note the path that set it.
4. When the line allows that level for the project, run `gh pr merge <PR> -R <github> --auto` with the repo's default merge method, `viewerDefaultMergeMethod` from `gh repo view <github> --json viewerDefaultMergeMethod`.
   Otherwise change nothing: the PR waits for a person.

Done when the user has the PR's level, the path that set it, and whether auto-merge is on.

## Setup mode

`setup <project>` chooses the levels a project may auto-merge.
Show each draft and write each part only after the user confirms it.

1. **Scan.** List the project's tracked files with `git -C <path> ls-files`, and show them sorted into the levels, by top-level folder and root file.
2. **`code_paths`**, only when the page lacks it.
   Draft it from the checkout's top-level tracked folders:
   - keep `skills/`, `plugins/`, a manifest folder such as `.claude-plugin/`, `.github/`, and every folder with code or scripts;
   - drop `docs/`, `projects/`, `wiki/`, `.claude/`, `.agents/`, and every other folder holding only Markdown, plain text and images.

   Name each root file that builds, configures or ships the project, such as `pyproject.toml` or `package.json`, and recommend adding it.
   Show the page's diff, and on confirmation add the line before the frontmatter's closing `---`.
   When the user declines, write nothing: every PR in the project stays at **everything else**.
3. **Levels.** Ask which levels may auto-merge in this project, recommending **docs only**; `none` records a project that may auto-merge nothing.
   Show the line's diff, and on confirmation set this project's entry, keeping every other project's.
   A new line goes just before the `## Home` heading, or at the end of `AGENTS.md`.
   When `AGENTS.md` holds more than one auto-merge line, or one you can't read, ask the user to fix it by hand first.
4. **Report** each file written and each part declined; the home's changes go in through the home's own commit flow.

## Future work

More levels between the two, such as tests only or config only, toward a risk-based PR categorizer.
