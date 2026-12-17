# Sizing: sidecar notes

How to size a change, read before starting one or running `to-spec` or `to-tickets`.
A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project they work on.

## Sizing

A code change that fits in one PR, with its design settled, skips the spec.
Open one issue for it, with no spec parent, and build it with `/implement` as a lone ticket, so its PR closes that issue and `code-review` runs before merge.
Anything that needs design discussion or more than one ticket takes a spec: `/to-spec`, then `/to-tickets`, then `/implement-spec`.
These four skills are user-invoked: ask the user to run the next one.

A change only to docs needs no issue: build it as a docs change, as [implement.md](implement.md) says.
A change that touches a path in the project's `code_paths` (the key on its page in the home's `projects/`) is not a docs change, whatever its files hold, and needs an issue.

## The tracker

`to-spec`, `to-tickets` and `implement-spec` run as the skills say, apart from this skill's notes: `to-spec` publishes the spec to the tracker, and `to-tickets` publishes its tickets.
Create, read and link issues with `gh`, as the project's issue-tracker docs say.
In a public project, call the Skill tool with "leak-check" and run its `text` script on each issue, PR or comment text before `gh` posts it.
Run it from the project's main checkout or a ticket worktree, since that checkout picks the project; run from the home, it skips the text as private.
