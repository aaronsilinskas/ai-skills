# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

This repo is multi-context: a root context for the terms the skills share, and `kaizen`, which remains until #369 deletes it.

- **`GLOSSARY-MAP.md`** at the repo root: it points at each context's glossary. Read each one relevant to the topic: the root `GLOSSARY.md` for homes, projects, the leak check and hooks, and `kaizen/GLOSSARY.md` for kaizen.
- **`docs/adr/`**: the decisions that govern the skills. Read ADRs that touch the area you're about to work in.
- **`kaizen/docs/adr/`** and **`kaizen/docs/domain.md`**: kaizen's own decisions and its domain map, of the code that exists.

The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) adds glossary terms and ADRs when terms or decisions actually get resolved.

## File structure

```
/
├── GLOSSARY-MAP.md
├── GLOSSARY.md           ← terms the skills share
├── docs/
│   └── adr/              ← decisions that govern the skills
└── kaizen/
    ├── GLOSSARY.md
    └── docs/
        ├── adr/          ← kaizen's decisions
        └── domain.md
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in its context's glossary, which `GLOSSARY-MAP.md` points to (the root `GLOSSARY.md`, or `kaizen/GLOSSARY.md` for kaizen). Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders), but worth reopening because…_
