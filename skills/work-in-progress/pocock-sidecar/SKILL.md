---
name: pocock-sidecar
description: "Notes that refine Matt Pocock's ea, research, code-review, implement and implement-spec skills, and how work is sized. Use before running any of them, or before starting a change or running to-spec or to-tickets. Work in progress."
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/*)
---

# pocock sidecar

Rules that refine Matt Pocock's skills, kept beside them so his skills stay as installed.

## Precedence

Where a note differs from Matt's skill, the note wins.
Everything a note leaves out, follow the skill as written.

## Notes

Read the notes file for the skill in hand, in full, before its first step:

- Running `ea`: [ea.md](ea.md).
- Running `research`: [research.md](research.md).
- Running `code-review`: [code-review.md](code-review.md).
- Running `implement`, for a ticket or a docs change: [implement.md](implement.md).
- Running `implement-spec`, as orchestrator: [implement-spec.md](implement-spec.md), with [implement.md](implement.md).
- A read-only audit, or repo evidence cited in an issue: **The main checkout is not the integration base** in [implement-spec.md](implement-spec.md).
- Starting a change, or running `to-spec` or `to-tickets`: [sizing.md](sizing.md).

The notes run the scripts in [scripts/](scripts/), in **this skill's folder**, `${CLAUDE_SKILL_DIR}`; where that variable is unexpanded, outside Claude Code or in the notes, it is the folder holding this file.
Run each as `sh "${CLAUDE_SKILL_DIR}/scripts/<name>.sh" ...`, typing that full path in every call: only the full path is pre-approved.
