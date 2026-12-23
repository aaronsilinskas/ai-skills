---
name: pocock-sidecar
description: "Notes that refine Matt Pocock's ea, research, code-review, implement and implement-spec skills in a home, plus the home's rule for sizing work into a docs change, a lone ticket or a spec. Use before running any of those skills, to-spec or to-tickets; when deciding whether a change needs an issue or a spec; when the user reports PRs merged or drops a ticket; when installing the prose-marks commit hook; or before a read-only audit. Work in progress."
---

# pocock sidecar

Rules that refine Matt Pocock's skills, kept beside them so his skills stay as installed.
A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project they work on.

## Precedence

Where a note differs from Matt's skill, the note wins.
Everything a note leaves out, follow the skill as written.

## Public projects

In a public project, call the Skill tool with "leak-check" before anything goes out (a commit, push, tag, merge, issue, PR, comment or release), and fix every leak it finds.

## Notes

Read the notes file for the work in hand, in full, before its first step:

- Running `ea`: [ea.md](ea.md).
- Running `research`: [research.md](research.md).
- Running `code-review`: [code-review.md](code-review.md).
- Running `implement`, for a ticket or a docs change: [implement.md](implement.md), then [ship.md](ship.md) once the work is committed.
- Running `implement-spec`, as orchestrator: [implement-spec.md](implement-spec.md).
- The user reports PRs merged, or a ticket is dropped unmerged: [finish.md](finish.md).
- Deciding whether a change needs an issue or a spec, or running `to-spec` or `to-tickets`: [sizing.md](sizing.md).
- Installing the prose-marks commit hook: [writing-for-agents.md](writing-for-agents.md).

## Read-only audits

A read-only audit, and any repo evidence cited in an issue, reads the default branch on `origin`, not the main checkout's working tree.
The main checkout may hold uncommitted drafts and lag `origin`, so reading it cites stale code or plans work that has already merged.
Fetch first, then read with `git -C <repo> show origin/<default>:<path>` and `git -C <repo> grep <pattern> origin/<default>`, or in a fresh worktree from `origin/<default>`.
