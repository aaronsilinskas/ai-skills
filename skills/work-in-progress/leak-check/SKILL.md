---
name: leak-check
description: "Check that text bound for a public repo names nothing private from the home. It checks private names and paths, not secrets or credentials. Use when the home's leak-check hook blocks a git commit, git push or gh post, before publishing text the hook does not see, or to install or update the hook in a home."
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*)
---

# Leak check

A **home** is the repo agent sessions start in, with a `projects/` folder registering each project they work on, one page per project.
The leak check keeps the home's private details out of its **public** projects. A private project is skipped with a message.

## The rules

Each rule refuses what the home's facts don't cover, and the script prints each finding's fix:

- **own reference**: one of the home's own patterns, `leak.own` in its `leak-check.toml`, in any case.
- **outside path**: a path under a home directory (`~`, `~<user>`, `$HOME`, `/home/<user>`, or the user's own in any case) outside the project's main checkout and the paths the home allows. The home, the other projects and a linked worktree's own folder are outside too, and so is the project's own path in another case than its page's. The homes of the container and CI users `node`, `runner` and `vscode` are not home directories here, unless one is the user's own. One counts as the user's own only when `HOME` is that folder, so a committed `/home/runner/...` path passes locally but is refused in GitHub Actions, where `HOME` is `/home/runner`. Every tracked file is checked, binary ones too; there a `~` path counts only with two folders of two or more characters, since a shorter one is likely noise. A placeholder is not a path: `~/` or `$HOME/`, at most one word, then only `<...>` or `$variable` folders, such as `~/<dir>/<name>`.
- **private repo**: `<owner>/<repo>` of an owner a registered project names, neither a registered public project nor allowed. Third-party owners are never flagged.

## The home

The scripts find the home through `LEAK_CHECK_HOME`, the home's root, or else through `leak-check.toml` in the current folder or above it.
The hook sets `LEAK_CHECK_HOME` from `CLAUDE_PROJECT_DIR` when it is unset; a run by hand from a project's checkout needs the variable set.
The patterns stay in the home, never in the public repo:

```toml
[leak]
own = ["<owner>/<home-repo>", "<the home's path>"]
allow = ["~/<tool-dir>", "<owner>/<archived-repo>"]   # optional: outside paths and repos to allow
```

## The hook

The check lives only in the home: a Claude Code `PreToolUse` hook on `Bash` in the home's `.claude/settings.json` runs `scripts/hook.py` from the home's copy of this skill.
No project repo holds a copy or a commit hook.

**Rule for agents:** run each `git commit`, `push`, `tag` or `merge`, and each `gh` post, alone, as one plain command in this form:

```sh
git -C <absolute path> commit -m "<plain text>"     # or -F <file>; tag and merge alike
git -C <absolute path> push -u origin <branch>      # always name the remote
gh issue|pr|release <verb> -R <owner>/<repo> --title "<plain text>" --body-file <file>
```

Text comes from `-m`, `--title`, `--body`, `--comment`, `--subject` or `--notes` with plain quoted text, or from an existing file.
A commit, a merge and an annotated or signed tag must give their message with `-m` or `-F`, never `--no-edit`; a `--ff-only` merge writes none and needs neither.
`git merge --abort`, `--quit` or `--continue`, alone, passes.
A gh post names `-R` right after its verb.
Ref names on the command line, such as a tag's name, and every other option value of a gh post are checked as text too.
The hook guards a command when one of its parts, split at `&&`, `|`, `;` and the like, runs git or gh with such a verb, or when something could hide one: a variable, glob or path in place of git or gh, a wrapper such as `env` or `xargs`, `eval`, `alias`, a shell given `-c` or its input, or an argument of any command but a reader such as `grep` or `echo` that names git or gh with such a verb, as `python3 -c` or `ssh` could run.
Reads such as `git log` or `gh pr view` pass, alone or chained, and so does text that only names a verb, such as a grep pattern or a branch name.
In this form it reads the target and the text exactly, runs the scripts below on a public target, and blocks the command when they refuse; a push is checked for the repo its remote names, and a remote whose push URLs name more than one repo, or a URL that is neither a GitHub repo nor a local path, is blocked.
It blocks every other form of a guarded command, such as one joined with `&&`, `|` or `;`, text with `$` or backquotes, a here-document, a missing `-C` or `-R`, or a `gh` post the form does not cover, such as `gh api` writes or `--fill`.
Each block names the form, so rewrite the command and rerun; stage files with `git add` in a call of its own.

Not checked:

- A commit, push or post made outside an agent session, such as from the user's terminal.
- Commands inside a script file, commands an interpreter builds from text that doesn't name git or gh with a guarded verb, and git or gh aliases already in the user's config.
- What a push sends beyond the checkout's tracked files: commit messages, earlier history, other branches and tags, such as a private checkout's commits pushed to a public remote.
- Commits that arrive through `fetch`, `pull`, `cherry-pick` or `rebase`; the hook blocks `revert`.
- An edit to the home's `projects/` pages or `leak-check.toml`, which can turn the check off. A home can deny those writes in its permissions.
- A script, alias, shell profile or git config that an agent writes itself, such as `core.fsmonitor` or a git hook, which runs commands the hook never sees.

## The scripts

Run each from the project's main checkout or one of its linked worktrees, such as a ticket worktree; that checkout picks the project.
A worktree outside the project's folder may name its own path only when `leak.allow` holds that folder.

| Script | Checks | When |
| --- | --- | --- |
| `sh "${CLAUDE_SKILL_DIR}/scripts/staged.sh"` | the index; file names passed are ignored | the hook runs it before an agent's commit |
| `sh "${CLAUDE_SKILL_DIR}/scripts/checkout.sh" [<checkout>]` | a checkout's tracked files, default the current one | the hook runs it before an agent's push; run it before a push the hook did not see |
| `sh "${CLAUDE_SKILL_DIR}/scripts/text.sh" [--repo <owner>/<repo>] [<file>...]` | the files named, or stdin when none or `-`, for `--repo`'s project or else the checkout's | the hook runs it before a `gh` post; run it on text the hook does not see |

`--repo` names the repo the text is bound for, so it may run from any folder; a repo the home doesn't register is checked as public.

Each exits 0 when nothing leaks or the project is private, and prints which.
Each exits 1 with `refused:` in two cases, and the refusal names its fix:

- **findings**: each as `<file>:<line>` (or `<file> line <n>` and `stdin line <n>` for text), then the rule, the match and the rule's fix. Fix every one, then run the script again until it passes.
- **setup**: the home, its `leak-check.toml` or the checkout can't be read, such as no home found. The refusal names the check that failed instead of findings; fix that, as it says, and run again.

Each exits 2 on a usage error, such as an unknown option, and prints its usage; so does `checkout` given more than one checkout.
No script checks a commit that is not checked out: the integrate steps check the merged tree in a worktree.

The scripts need `python3`, 3.11 or later.

## Install

To install or update the hook in a home, follow [install.md](install.md).
