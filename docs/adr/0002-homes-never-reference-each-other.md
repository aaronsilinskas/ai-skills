# Homes never reference each other

A user may keep separate homes for unrelated areas of work, and the main risk is information crossing between them.
So no home names or describes another, not even in a git-ignored file, and every isolation rule is built from the current home's own facts: its name, repo and path, its registered projects, and the owners those repos imply.
`setup-home` carries the rule in its home-rules seed, which every home's `## Home` section equals, and that seed's **Leak check** rule applies it to public text.
The skills follow the same rule: their text, seeds and tests name no real home, nor any owner or project taken from one.
Naming this repo, or the public source a skill is credited to, is fine.

## Considered Options

- **Foreign patterns**: each home lists the other homes' paths and owners to block, committed or in a local untracked file.
  Rejected, because the list itself is a cross-reference.
- **Hashed patterns**: rejected; still a reference, and text search can't match hashes.
- **Owner-level boundaries**: unworkable, because one GitHub owner may hold repos in more than one home, so the boundary is per repo.

## Consequences

Built from the home's own facts alone, the rules flag some legitimate text, such as a tool's settings folder or an archived repo.
So the home may hold, in a section of its own in `AGENTS.md` outside the seeded `## Home` section, an allow list of outside paths and repos that public text may name, naming only this home's facts.
Third-party owners are never flagged.
[ADR 0006](0006-leak-rule-guards-public-text-only.md) narrows enforcement to public projects, and sets what the leak check treats as private.
