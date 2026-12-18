---
name: leak-check
description: "Leak check: review what you commit, push, tag, merge or post (issue, PR, comment, release) to a public project, so it names nothing private from the home: its name, paths or private projects. Use before each of those in a public project. Not for secrets or credentials."
---

# Leak check

A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project.
The goal: nothing you commit, push or post to a **public** project leaks a private detail of the home.
A project is public when its page in `projects/` says `public: true`, or when the home has no page for it, such as an upstream repo; only a private project's page skips the check.
You are the only guard: nothing else runs this check, so run it each time, by reading.

## What is private

Read the home's `AGENTS.md` and every page in its `projects/` before the first check, and follow any rule they add.
The home's `AGENTS.md` may hold an allow list of paths and repos that public text may name: each passes, even where the list below calls it private.
Private, in a public project's text:

- the home: its name, its repo (`<owner>/<repo>`, in a URL too) and its local path;
- the home's private projects: their names and repos;
- any other repo of the home's owners that no page marks public;
- every path under a user's home directory, the public project's own checkout included, such as `~/...`, `$HOME/...`, `/Users/<user>/...` or `/home/<user>/...`.

A placeholder such as `~/<dir>` or `<owner>/<repo>`, and a path relative to the project's root, name nothing private, so both pass.
Judge by what the text points to, not by its spelling: a respelled path, another case or a shortened name that still identifies the home or a private project leaks.
A common word that only matches a name does not.

## How

1. Read all of what goes out:
   - a commit: the staged diff and the message;
   - a push: every commit not yet on the remote, each message and diff;
   - a tag or merge: its message, and a merge's merged changes;
   - a post (issue, PR, comment or release): its title and its body.
2. Note each leak, by the rules in **What is private**.
3. Fix each leak:
   - point to a skill by name in place of a private file or script;
   - write a placeholder in place of a private path or repo;
   - reword to drop a private name; when the text cannot do without one, stop and ask the user.

   For a leak in a commit already made, amend or rewrite that commit before the push, so the leak leaves the history.
4. Read everything step 1 lists again, as fixed. The check is done when a full read finds no leak.
