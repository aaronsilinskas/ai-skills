# Leak fixes

How `setup-kaizen` fixes a leak check finding: read it when the **Leak check** section's run refuses with `refused: leak check:`.
Run every command from the home's root; `${CLAUDE_SKILL_DIR}` is this skill's folder, the one that holds this file.

## Choose the fix

Read the line around the match before choosing.

| Fix | When it fits | What it writes |
| --- | --- | --- |
| **Register** the project | The path is in, or the repo is, a project this home's sessions work on | Nothing: the user runs `/setup-home add <path>` from the home's root, which writes the project's page, then reruns `setup-kaizen`, whose **Registry keys** section adds its `check` and `code_paths` |
| **Allow** it in `kaizen.toml` | The text is this home's own fact that no page can cover: a tool's settings folder, such as `~/.config/<tool>`, or an archived repo of this home's | The match appended to `leak.allow` in `kaizen.toml` |
| **Remove** the text | The text is incidental, such as an example or a stale path, or it names work outside this home | The line rewritten without it, such as a placeholder `~/<dir>` for a path |

An own reference, in a public project, has one fix: remove the text, naming a skill in place of a link to the home's files.

A `leak.allow` entry names only this home's facts:

- the narrowest path that covers the match, never a parent folder that holds work outside this home, and never one holding the home's root, which kaizen refuses;
- an `owner/repo` this home's own work uses.

Homes never reference each other, so when the user can't say a match is this home's, recommend **Remove**.

Name the fix to the user by what it does to the file, such as "replace `<a folder outside this home>` with `~/<dir>`", rather than by the rule or this table, which are for choosing it.

## Draft and write it

Show each proposed write as a diff from the fix's script, and run its `write` only after the user confirms.

- **Allow**: `marker.sh allow` appends the match to `leak.allow`.
  On a `refused:` line, for a path that is the home's root or a folder above it, recommend a narrower path, or **Remove**.

  ```sh
  sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" allow print <match> | diff -u kaizen.toml -
  sh "${CLAUDE_SKILL_DIR}/scripts/marker.sh" allow write <match>
  ```

- **Remove**: `leak-remove.sh` rewrites the finding's line with each occurrence of the match replaced by the replacement you chose, such as `~/<dir>`.
  When the fix rewrites more of the line than the match, such as a skill's name in place of a link, pass the part of the line to drop as the match.

  ```sh
  sh "${CLAUDE_SKILL_DIR}/scripts/leak-remove.sh" print <file> <line> <match> <replacement> | diff -u <file> -
  sh "${CLAUDE_SKILL_DIR}/scripts/leak-remove.sh" write <file> <line> <match> <replacement>
  ```

- **Register**: no write; list the `/setup-home add <path>` run in the end report.
