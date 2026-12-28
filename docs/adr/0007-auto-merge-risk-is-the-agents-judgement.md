# Auto-merge risk is the agent's judgement, not a path rule

The `auto-merge` skill places each PR at a **Risk level** by the agent's own assessment of its door and **Blast radius**, plus a check for text an **Outsider** wrote, and the home's `AGENTS.md` names the highest level each project may auto-merge.
It replaced a path rule: a page key listed a project's code paths, and a PR that touched none of them sat at the lower of two levels, and any other at the higher.
The `pocock-sidecar` skill's sizing rule follows the same idea: a **Low risk** change needs no issue.

We chose judgement because a path says little about harm.
A path rule fails both ways: a docs file that agents read, such as skill text, can change what users see, while a refactor under a code path can harm no one.
Judging by the behaviour users see, and failing closed to the higher level, fits what the rule was for.

That check is the one input that isn't a judgement: a PR is **High risk** when an **Outsider** wrote any of what it brings in.
Agents read and follow text, so an outsider's could argue its own way to a merge that no person has read.
A re-vendor's byte-identity proves where its text came from, not that it is safe, so its source is checked too.

## Considered Options

- **Keep the path rule.** Rejected: it ranked changes by where they live, not by what they could break, and each project needed a setup step to list its paths.
- **A script that computes the level.** Rejected: the judged inputs (door, blast radius, whether a refactor claim holds) need reading the change, so a script would rebuild the path rule.

## Consequences

- The assessment is only as good as the agent's reading, so the skill fails closed: an unverified claim or an unreadable change is **High risk**.
- A home's `AGENTS.md` line in the old form no longer reads, so nothing auto-merges there until the user rewrites it.
