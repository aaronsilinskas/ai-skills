# improve-codebase-architecture: sidecar notes

Refinements to the `improve-codebase-architecture` skill.
Put these rules in the scan agent's brief, since it starts with a fresh context window.

## Check every claim before it goes on a card

A card's claims become issues, and a wrong claim on a card misleads the triage and the grilling that follow.
On 2026-12-16, about 8 claims across 5 cards were wrong or overstated: counts ("5 configs" for 4), places ("the fixes landed in `main()`"), timing ("the check runs mid-game"), and coverage ("only the pure filters are tested").

- **Check each claim against the code, repo-wide.** Before a claim goes on a card, find the lines that prove it, and cite them as `path:line` at the commit read. A count, a place, a time or a test coverage claim needs its own search. Negative claims follow the rules in [research.md](research.md).
- **Mark each claim on the card.** Write "checked" beside a claim that a search or a test run proves, and "read" beside a claim that comes only from reading code. The main session checks the "read" claims before it files an issue.
- **Look for a reason before you call it friction.** Before a card calls something shallow or repeated, read the docstrings, GLOSSARY entries and ADRs near it. If the design is deliberate (a split that keeps one vocabulary out of a module, a field list that cannot drift), the card says so and weighs that reason.
- **Read the ADRs on the subsystem first.** Also read the project's decisions on automatic behavior: a user may reject a deeper module that acts in ways its callers cannot see.
