---
name: kaizen-workflows
description: "A kaizen home's rules for running to-spec, grill-with-docs, to-tickets, implement, implement-spec, triage, to-idea and wayfinder. Use before running any of them, or before creating, reading or linking issues in a kaizen home. Work in progress."
---

# kaizen workflows

The rules a kaizen home follows when it runs the vendored skills, kept here so the vendored skills stay as installed.

## Precedence

Where rules differ, the home overlay wins over these notes, and these notes win over the vendored skill.

Read the home overlay, `docs/agents/home-overlay.md` in the home, alongside the notes file below.
Each of its headings names the notes file its rules add to, such as `## implement.md: start a ticket worktree`.
The overlay is the home's own file, which neither this skill nor any tool writes.
A home with no overlay follows these notes as written.

## Notes

Read the notes file for the work in hand:

- Building a ticket or a docs change (`implement`): [implement.md](implement.md).
- Running `implement-spec`, as orchestrator: [implement-spec.md](implement-spec.md).
- Issue-tracker work (creating, reading or linking issues, `triage`, `to-idea`, `wayfinder`): [issue-conventions.md](issue-conventions.md).
- A read-only audit, or repo evidence cited in an issue: **The main checkout is not the integration base** in [implement-spec.md](implement-spec.md).
- Sizing a change, or running `to-spec`, `grill-with-docs`, `to-tickets` or the spec workflow: [workflows.md](workflows.md).
