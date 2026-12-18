---
name: leak-check
description: "Review what goes out to a public project so it names nothing private from the home: its name, paths or other projects. Use before a git commit, push, tag or merge in a public project, and before posting an issue, PR or comment to one. Not for secrets or credentials."
---

# Leak check

A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project.
The goal: nothing you commit, push or post to a **public** project leaks a private detail of the home.
A project is public when its page in `projects/` says `public: true`; a private project needs no check.
The check is your own review, with judgement: no script, hook or config file runs it.
It covers names and paths only; secrets and credentials are out of its scope.

## What is private

Read the home's `AGENTS.md` and every page in its `projects/` before the first check, and follow any rule they add.
Private, in a public project's text:

- the home: its name, its repo (`<owner>/<repo>`, in a URL too) and its local path;
- the home's other projects: their names, repos and local paths;
- every local path outside the public project's own files, its own absolute path included, such as `~/...`, `$HOME/...`, `/Users/<user>/...` or `/home/<user>/...`.

A placeholder such as `~/<dir>` or `<owner>/<repo>` names nothing, so it passes.
Judge by what the text names, not by its spelling: a respelled path, another case or a partial name still leaks.

## When

Check in a public project:

- before each commit, push, tag or merge;
- before each issue, PR, comment or release text you post to it, title included.

## How

1. Read all of what goes out:
   - a commit: the staged diff and the message;
   - a push: every commit not yet on the remote, each message and diff;
   - a tag or merge: its message, and a merge's merged changes;
   - a post: its title and its body.
2. Note each leak, by the rules in **What is private**.
3. Fix each leak:
   - name a skill in place of a private file;
   - write a placeholder in place of a private path or repo;
   - remove a private name the text does not need.
   For a leak in a commit already made, amend or rewrite that commit before the push.
   Ask the user before you rewrite commits that are already on a remote.
4. Read the fixed text again. The check is done when a full read finds no leak.
