---
name: leak-check
description: "Leak check: before each commit, push, tag, merge or post (issue, PR, comment, release, or an edit to one) in a public project, review that it names nothing private from the home: its name, paths or private projects. Not for secrets or credentials."
---

# Leak check

A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project.
The goal: nothing you commit, push or post to a **public** project leaks a private detail of the home.
A project is public when its page in `projects/` says `public: true`, or when the home has no page for it, such as an upstream repo; only a private project's page skips the check.
You are the only guard: nothing else runs this check, so run it each time, by reading.

## What is private

Read the home's `AGENTS.md` and every page in its `projects/` before the first check, and follow any rule they add, such as an allow list of outside paths and repos that public text may name.
Private, in a public project's text:

- the home: its name, its repo (`<owner>/<repo>`, in a URL too) and its local path;
- the home's private projects: their names and repos;
- any other repo of the home's owners, whatever its GitHub visibility, unless a page marks it public or the allow list names it;
- every path under a user's home directory, the public project's own checkout included, such as `~/...`, `$HOME/...`, `/Users/<user>/...` or `/home/<user>/...`.

A placeholder such as `~/<dir>` or `<owner>/<repo>`, and a path relative to the project's root, name nothing private, so both pass.
Judge by what the text points to, not by its spelling: a respelled path, another case or a shortened name that still identifies the home or a private project leaks.
A common word that only matches a name does not.

## How

1. Read all of what goes out:
   - a commit: the staged diff and the message;
   - a push: the branch name, and each message and diff of every commit the remote lacks: those past the branch's remote tip, or on a new branch, those the remote's default branch lacks;
   - a tag: its name and message;
   - a merge: its message and the merged changes;
   - a post (issue, PR, comment or release), or an edit to one: its title and its body.
2. Note each leak, by the rules in **What is private**.
3. Fix each leak:
   - point to a skill by name in place of a private file or script;
   - write a placeholder in place of a private path or repo;
   - reword to drop a private name; when the text cannot do without one, stop and ask the user.

   For a leak in a commit not yet pushed, amend or rewrite that commit before the push, so the leak leaves the history.
   A leak already pushed or posted, a post you are editing included: stop, tell the user where it is, and leave the force-push, deletion or edit to them.
4. Read everything step 1 lists again, as fixed. The check is done when a full read finds no leak.

## Not checked

The check misses what is committed, pushed or posted outside an agent session, and content you cannot read as text, such as images and binaries.
When what goes out holds such a file, name it to the user, so they can check it.
