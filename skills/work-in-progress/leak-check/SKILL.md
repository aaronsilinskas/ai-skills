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

Install the check where it runs with no skill loaded, and rerun the install to keep it current.
Show the user every change as a diff, and write only what they confirm.
When nothing differs, report "in step" and write nothing.

**In a public repo**, from its root:

1. Copy `leak_check.py`, `staged.sh`, `checkout.sh` and `text.sh` from this skill's `scripts/` into the repo's `.leak-check/`, replacing each copy that differs.
2. Add this hook to a `repo: local` item of `.pre-commit-config.yaml`, in place of kaizen's `kaizen hook leak-check` entry when the config holds one, so one leak check runs per commit:

   ```yaml
   - id: leak-check
     name: leak check
     entry: sh .leak-check/staged.sh
     language: system
     pass_filenames: false
   ```

The copies and the entry name no home and no home path.
Then the user commits `.leak-check/` and the config, and runs `pre-commit install` in the main checkout when the hook is not yet installed.

**In a home**, from its root:

1. Create `leak-check.toml` holding a copy of the `[leak]` table of `kaizen.toml`.
2. Set `env.LEAK_CHECK_HOME` in `.claude/settings.json` to the home's main checkout, written from `~`, beside `KAIZEN_HOME`.

Leave `kaizen.toml` and `KAIZEN_HOME` as they are: kaizen's hooks still read them.
When `leak-check.toml` already exists and its `[leak]` table differs from `kaizen.toml`'s, tell the user, and let them choose which to keep.
After the write, the session must restart in the home to read the new variable.
