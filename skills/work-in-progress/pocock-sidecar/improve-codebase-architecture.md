# improve-codebase-architecture: sidecar notes

Refinements to the `improve-codebase-architecture` skill.
Put these rules in the scan agent's brief, since it starts with a fresh context window.

## Check every claim before it goes on a card

A card's claims become issues, so a wrong claim misleads the triage and the grilling that follow.

- **Check each claim against the code, repo-wide.** Find the lines that prove it, and cite them as `path:line` at the commit read. A count, a place, a timing or a test-coverage claim needs its own search. Negative claims follow the rules in [research.md](research.md).
- **Mark each claim on the card.** Write "checked" beside a claim that a search or a test run proves, and "read" beside one that comes only from reading code. The main session checks the "read" claims before it files an issue.
- **Look for a reason before you call it friction.** Read the docstrings, GLOSSARY entries, ADRs and domain invariants near the code. If the design is deliberate, the card says so and weighs that reason.
- **Read the project's decisions on automatic behavior.** A user may reject a deeper module that acts in ways its callers cannot see.

## Size the change to the friction

- **Check what depends on the current shape.** Before a merge or a move, list who imports each module, and from where, and which tests find code by its shape, such as by reflection.
- **Apply the deletion test to the proposal.** Say how many callers or cases the change helps, and whether the after-state removes code or only moves it.
- **Offer the smallest version.** Beside the full deepening, name the smallest change that removes the friction. When the gain is unclear, add before-and-after pseudo code for one case.
