# The leak check guards public text only

The leak check protects against one harm: a home's details reaching a public repo.
It covers only a public project, or one the home has no page for, such as an upstream repo: what an agent commits, pushes, tags or merges there, and the issue, PR, comment and release text it posts there; a private project is never checked.
In a public project it treats as private the home's name, repo and path, its private projects, every repo of the home's owners that no page marks public, and every path under a user's home directory.
Placeholders, such as `~/<dir>` or `<owner>/<repo>`, name nothing, and the home's `AGENTS.md` may hold an allow list of outside paths and repos that public text may name.

The `leak-check` skill carries the check as the agent's own review, with no script, hook or config file.
It learns what is private from the home's `projects/` pages and `AGENTS.md`.

We chose the public-only scope because every leak the check stopped was text bound for a public repo, while its private-project rules stopped none and cost the most: setup workarounds on a new home, which is untracked and private, findings under the wrong home's rules, and allow-list entries.
Text crossing between the user's own private repos costs little, since only the user reads both.
We chose a review over a script because each review round of the scripts and their hook found new gaps (#396), and the hook blocked safe commands.

This narrows ADR 0002's enforcement; its rule that no home names or describes another stays.

## Considered Options

- **Keep checking every project.** Rejected: its private-side findings were friction with no leak stopped.
- **Scripts run by a Claude Code hook in the home, as a hard stop before each agent commit, push and post.** Used until 2026-12-18 and dropped in #406: the mechanical rules kept missing leaks, and the hook blocked safe commands.
- **Copy the leak-check scripts into each public repo and run them from its pre-commit config.** Rejected: it checks terminal commits too, but every repo holds a copy that can drift from the skill.
- **Allow registered private repos in public text, as before.** Rejected: registering a private repo doesn't make its name safe to publish.

## Consequences

- The agent is the only guard: a commit, push or post from the maintainer's own terminal or editor is not checked.
- The check works only as well as the agent's reading, so the skill has it read everything that goes out again once fixed.
