# Sizing: sidecar notes

The home's rule for sizing a change, and notes for writing a spec.
Read it before deciding whether a change needs an issue or a spec, or running `to-spec` or `to-tickets`.

## Sizing

A code change that fits in one PR, with its design settled, skips the spec.
Open one issue for it, with no spec parent, and build it with `/implement` as a lone ticket, so its PR closes that issue and `code-review` runs before merge.
Anything that needs design discussion or more than one ticket takes a spec: `/to-spec`, then `/to-tickets`, then `/implement-spec`.
These four skills are user-invoked: ask the user to run the next one.

A change only to docs needs no issue: build it as a docs change, as [implement.md](implement.md) says.
A change that touches a path in the project's `code_paths` (the key on its page in the home's `projects/`) is not a docs change, whatever its files hold, and needs an issue.

## Writing a spec

Check couplings before a scope rule.
For each file or key the spec deletes or moves, run `git grep <name> origin/<default>`, and settle every hit in the spec before it says any file or key does not change: the hit changes too, or the spec says why it need not.

For each new script and test, the spec names its language and the minimum runtime version it must run on, such as Python 3.11.

## The tracker

`to-spec`, `to-tickets` and `implement-spec` run as the skills say, apart from this skill's notes: `to-spec` publishes the spec to the tracker, and `to-tickets` publishes its tickets.
Create, read and link issues with `gh`, as the project's issue-tracker docs say.
In a public project, call the Skill tool with "leak-check" and pass the leak check on each issue, PR or comment text before `gh` posts it.
