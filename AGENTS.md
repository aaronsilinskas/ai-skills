# Agent notes

This repo is a skill source, and it uses its own skills while working on itself.

- **Every skill lives under `skills/`.** The ones copied from [Matt Pocock's skills](https://github.com/mattpocock/skills) are this repo's own: edit them here, like any other skill. `UPSTREAM.md` says how to pull in a later fix of his.
- **`.claude/skills/` holds only symlinks** to the skills this repo uses on itself. Never install a skill over them.
- **Conventions.** Follow the [Conventions](./CONTRIBUTING.md#conventions) in `CONTRIBUTING.md` when adding or editing a skill.
- **READMEs are for a new user.** Each README says what problem it solves and how to try it, and describes only the current state. History belongs in ADRs, release notes and git; maintainer material belongs in `CONTRIBUTING.md`.
- **Research lives in-repo.** Research that still describes the repo goes under `docs/research/` and lands through small PRs; delete a study once it is no longer current. Do not create throwaway `research/<name>` branches.
- **Check before a PR.** Run `bash scripts/check.sh` before opening a PR, and fix every failure it reports. `CONTRIBUTING.md`'s [Consistency check](./CONTRIBUTING.md#consistency-check) section says what it covers.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues on `aaronsilinskas/ai-skills`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Uses the default five triage labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: the root `GLOSSARY.md` holds the terms the skills share, and `docs/adr/` the decisions that govern them. See `docs/agents/domain.md`.
