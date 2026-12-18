# The leak check guards public text only

_Carried by the `leak-check` skill since 2026-12-17 (#372): its `staged`, `checkout` and `text` scripts are the current implementation, and the installed `staged` hook keeps the hard stop below with no skill loaded; kaizen's own leak check, in its hook and commands, stays until #369 removes kaizen, but no skill runs it._

The leak check protects against one harm: a home's details reaching a public repo.
It runs only for a public project, on commits, on `spec integrate`, on `project leak-check`, and on the issue, spec and PR text kaizen sends to GitHub; a private project is never checked.
In a public project it refuses the home's own leak patterns, every local path outside the project, and every repo of the home's owners that is not a registered public project, whether the home registers it or not.
Placeholders (`~/` and at most one generic word, optionally followed by a `<...>` folder and anything after it) are not paths, and `leak.allow` still allows a named path or repo.

We chose this because every leak the check stopped was text bound for a public repo, while its private-project rules stopped none and cost the most: setup workarounds on a new home, which is untracked and private, findings under the wrong home's rules, and `leak.allow` entries.
Text crossing between the user's own private repos costs little, since only the user reads both.

This narrows ADR 0002's enforcement; its rule that no home names or describes another, in what kaizen prints or writes, stays.

## Considered Options

- **Keep checking every project.** Rejected: its private-side findings were friction with no leak stopped.
- **Move the check into a skill an agent runs with judgement.** Rejected for now: the narrowed rules are mechanical, and a hard stop before publishing must run without a skill loaded.
- **Allow registered private repos in public text, as before.** Rejected: registering a private repo doesn't make its name safe to publish.
