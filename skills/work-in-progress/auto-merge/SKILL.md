---
name: auto-merge
description: "Place a PR at a risk level and turn on its auto-merge when the home allows that level. Use only when the home's AGENTS.md says to, after opening a PR, or with setup <project> to choose a project's levels."
argument-hint: "[setup <project>]"
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*)
---

# Auto-merge

Decide by **risk level** whether a PR may merge itself once its checks pass, in a home where agent sessions start.

- **Home**: the repo where sessions start, with a project registry in `projects/`, one page per project, as `/setup-home` makes it.
- **`code_paths`**: the page key listing, comma-separated, the paths a docs change may not touch: an entry ending in `/` covers a folder, any other names one file, and `*`, `?` and `**` make a glob. `code_paths: ,` declares a project with no code.
- **The line**: the one line in the home's `AGENTS.md` that turns this skill on and records which levels each project may auto-merge. With no line, nothing auto-merges.

## Risk levels

Lowest risk first:

1. **docs only**: every changed path is outside the page's `code_paths`.
2. **everything else**: a changed path is under `code_paths`, or the page has no usable `code_paths`, so a project not set up fails closed.

A renamed file counts by its old path and its new one.

## Scripts

The scripts are in [scripts/](scripts/), in **this skill's folder**, `${CLAUDE_SKILL_DIR}`; where that variable is unexpanded, outside Claude Code, it is the folder holding this file.
Run each from the home's root as `sh "${CLAUDE_SKILL_DIR}/scripts/<name>.sh" ...`, typing that full path in every call: only the full path is pre-approved.
Each script's header lists its arguments, every line it prints and its exit codes; read the output for the result, since a script exits non-zero by design to report a state, as `diff -u` does when it shows a diff.
Read and write the page and the line only through the scripts, so each run reads and writes them the same way.

## Modes

- **PR mode**, after opening a PR in a project the line names.
- **Setup mode**, `setup <project>`: choose the levels a project may auto-merge.

### PR mode

Find the project's page: the one whose `github` is the PR's repo. Then run:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/pr.sh" projects/<page>.md <pr number>
```

It reads the PR's changed paths with `gh pr diff`, places the PR at a level, reads the levels the line allows, and runs `gh pr merge --auto` with the repo's default method, as GitHub reports it, only for an allowed level.
The script is the only path to the merge: a PR it leaves alone stays for a person to merge.
Report its `level:`, `set by:` and `outcome:` lines to the user as they are, so they see why the PR did or did not auto-merge.
On exit 1, also report gh's message; on exit 2, report the `outcome:` reason and any `finding:` line, which names its fix.

Done when the user has the PR's level, what set it, and the outcome.

### Setup mode

Ask nothing and write nothing until the user has seen each draft; write each part only after they confirm it.

1. **Scan.** Run:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" check projects/<page>.md
   ```

   It shows the project's tracked paths sorted into the levels, and, when the page lacks `code_paths`, the folders kept and dropped and a draft.
   A `finding:` line stops the run: report it with its fix.
   Done when you have the scan's output.
2. **`code_paths`**, only when the scan printed `code_paths: missing`.
   Show the kept and dropped folders beside the draft, and the page's diff:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" print projects/<page>.md | diff -u projects/<page>.md -
   ```

   The draft holds folders only, so the scan lists root files such as `pyproject.toml` or `package.json` under **docs only**: name each root file that builds, configures or ships the project, and recommend adding it to the draft.
   Ask the user to confirm or edit the draft. On confirmation, write it, adding the edited line as one more argument, such as `"code_paths: src/, pyproject.toml"`, when they changed it:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" write projects/<page>.md
   ```

   Then run the scan's `check` again, so the sorting follows the written key.
   When they decline, write nothing: every PR in the project stays at **everything else**.
   Done when the page sets `code_paths`, or the user declined it.
3. **Levels.** Read the current record, naming the project by its page's name:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/allow.sh" read <page name>
   ```

   Show the sorting by level, and ask which levels may auto-merge in this project, recommending **docs only**; `none` records a project that may auto-merge nothing.
   Show the line's diff:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/allow.sh" print <page name> "docs only" | diff -u AGENTS.md -
   ```

   On confirmation run the same command with `write` in place of `print`, and without the `| diff` part.
   A new line goes just before the `## Home` heading, or at the end of `AGENTS.md`; the user may move it anywhere, as long as they keep it whole.
   A `finding:` line means the line is not as the script writes it: show it and ask the user to fix it by hand first.
   Done when the line records the user's answer for the project, or they declined.
4. **Report** each file written, each part declined, and that the home's changes go in through the home's own commit flow.

## Future work

More levels between the two, such as tests only or config only, toward a risk-based PR categorizer: each adds its rule to `level.sh` and its name to the levels `allow.sh` accepts.
