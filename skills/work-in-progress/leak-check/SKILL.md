---
name: leak-check
description: "Check that text bound for a public repo names nothing private from the home: its own repo or paths, local paths outside the project, or the private repos of its owners. Use before a push the commit hook did not see, before posting issue, PR or comment text to a public repo, when the leak-check hook refuses a commit, or to install or update that hook in a repo or the home file in a home."
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*)
---

# Leak check

A **home** is the repo agent sessions start in, with a `projects/` folder registering each project they work on, one page per project.
The leak check keeps the home's private details out of its **public** projects. A private project is skipped with a message.

## The rules

Each rule refuses what the home's facts don't cover:

- **own reference**: one of the home's own patterns, `leak.own` in its `leak-check.toml`.
- **outside path**: a local path (`~/…`, or the user's home directory followed by more) under neither the project's `path`, the checkout being checked, the `worktree_root` its page may set, nor a path the home allows. The home and the other projects are outside too. A placeholder (`~/` and at most one generic word, optionally followed by a `<...>` folder and anything after it) is not a path.
- **private repo**: `<owner>/<repo>` whose owner is one a registered project's `github` names, but which is neither a registered public project nor allowed. Third-party owners are never flagged.

## The home

The scripts find the home through `LEAK_CHECK_HOME`, the home's root, or else through `leak-check.toml` in the current folder or above it.
The patterns stay in the home, never in the public repo:

```toml
[leak]
own = ["<owner>/<home-repo>", "<the home's path>"]
allow = ["~/<tool-dir>", "<owner>/<archived-repo>"]   # optional: outside paths and repos to allow
```

## The scripts

Run each from the project's main checkout or one of its linked worktrees, such as a ticket worktree; that checkout picks the project.

| Script | Checks | When |
| --- | --- | --- |
| `sh "${CLAUDE_SKILL_DIR}/scripts/staged.sh"` | the index; file names passed are ignored | the pre-commit hook runs it on each commit |
| `sh "${CLAUDE_SKILL_DIR}/scripts/checkout.sh" [<checkout>]` | a checkout's tracked files, default the current one | before a push the hook did not see |
| `sh "${CLAUDE_SKILL_DIR}/scripts/text.sh" [<file>...]` | the files named, or stdin when none or `-` | before `gh` posts issue, PR or comment text |

Each exits 0 when nothing leaks or the project is private, and prints which.
A refusal exits 1 and lists each finding as `<file>:<line>` (or `<file> line <n>` and `stdin line <n>` for text), then the rule, the match and the rule's fix.
Fix every finding the way its fix says, then run the script again until it passes.
The scripts need `python3`, 3.11 or later.

## Install

The install step puts the check where it runs with no skill loaded, and keeps it current.
Run it from the root of the repo or home it installs into, as `sh "${CLAUDE_SKILL_DIR}/scripts/install.sh" <where> <mode>`:

- `repo` copies `leak_check.py`, `staged.sh`, `checkout.sh` and `text.sh` into the repo's `.leak-check/` folder, and adds this local hook to its `.pre-commit-config.yaml`, in place of kaizen's leak-check entry when the config holds one:

  ```yaml
  - id: leak-check
    name: leak check
    entry: sh .leak-check/staged.sh
    language: system
    pass_filenames: false
  ```

- `home` creates `leak-check.toml` from the `[leak]` table of `kaizen.toml`, and adds `env.LEAK_CHECK_HOME` beside `KAIZEN_HOME` in `.claude/settings.json`.
  It never edits `kaizen.toml` or `KAIZEN_HOME`: kaizen's hooks still read them.

Each `<where>` takes three modes, in this order:

1. `check` prints one line per part to change (`missing:`, `differs:`, `replace:` or `remove:`) and one per `finding:`, or `in step`. It exits 0 only for `in step`; then stop.
2. `diff` prints every change: a diff of each edited or drifted file, and one line per new copy. Show it to the user in full, with each `finding:`, and ask to write it.
3. `write`, only after the user confirms, makes those changes and prints `written: <file>` for each.

A `finding:` is a part the write leaves alone, such as `leak-check.toml` and `kaizen.toml` holding different `[leak]` tables: tell the user its fix.
After a `repo` write, the user commits `.leak-check/` and the config, and runs `pre-commit install` in the main checkout when the hook is not yet installed.
After a `home` write, the session must restart in the home to read the new variable.
