# The leak check guards public text only

_Carried by the `leak-check` skill since 2026-12-17 (#372): its `staged`, `checkout` and `text` scripts are the current implementation, and since #397 its Claude Code hook in the home's settings keeps the hard stop below with no skill loaded; kaizen's own leak check, in its hook and commands, stays until #369 removes kaizen, but no skill runs it._

_Changed on 2026-12-18 (#406): the `leak-check` skill now carries the check as the agent's own review, with no script, hook or config file, so the hard stop below is gone.
The maintainer chose the option rejected below, "Move the check into a skill an agent runs with judgement", after each review round of the scripts and hook found new gaps (#396) and the hook blocked safe commands.
The skill learns what is private from the home's `projects/` pages and `AGENTS.md`.
The public-only scope above stands, and the skill restates its rules: the home's name, repo and path, its private projects, its owners' repos that no page marks public, and paths under a home directory.
In place of `leak.allow`, the home's `AGENTS.md` may allow a name.
kaizen's own leak check stays until #369._

The leak check protects against one harm: a home's details reaching a public repo.
It runs only for a public project, on commits, on `spec integrate`, on `project leak-check`, and on the issue, spec and PR text kaizen sends to GitHub; a private project is never checked.
In a public project it refuses the home's own leak patterns, every local path outside the project, and every repo of the home's owners that is not a registered public project, whether the home registers it or not.
Placeholders (`~/` and at most one generic word, optionally followed by a `<...>` folder and anything after it) are not paths, and `leak.allow` still allows a named path or repo.

We chose this because every leak the check stopped was text bound for a public repo, while its private-project rules stopped none and cost the most: setup workarounds on a new home, which is untracked and private, findings under the wrong home's rules, and `leak.allow` entries.
Text crossing between the user's own private repos costs little, since only the user reads both.

This narrows ADR 0002's enforcement; its rule that no home names or describes another, in what kaizen prints or writes, stays.

## The hard stop covers agents only

Since #397 (2026-12-18), the hard stop is a Claude Code `PreToolUse` hook that lives only in the home and runs the scripts from the home's copy of the skill.
It guards an agent's `git commit`, `push`, `tag` and `merge` and `gh` posts: each must be one plain command naming its target (`git -C <path>`, `gh -R <owner>/<repo>`) and its text, or the hook blocks it; no project repo holds a copy or a commit hook.
So a commit, push or post from the maintainer's own terminal or editor is not checked.
The maintainer accepted that gap on 2026-12-18, in exchange for one copy of the check, in the home, that no repo's copy can drift from.

## Considered Options

- **Keep checking every project.** Rejected: its private-side findings were friction with no leak stopped.
- **Move the check into a skill an agent runs with judgement.** Rejected for now: the narrowed rules are mechanical, and a hard stop before publishing must run without a skill loaded.
- **Copy the scripts into each public repo and run them from its pre-commit config.** Rejected in #397: it checks terminal commits too, but every repo holds a copy that can drift from the skill.
- **Allow registered private repos in public text, as before.** Rejected: registering a private repo doesn't make its name safe to publish.
