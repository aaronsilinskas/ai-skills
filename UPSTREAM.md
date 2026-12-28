# Upstream baseline

Many of this repo's skills are copies of [Matt Pocock's skills](https://github.com/mattpocock/skills), owned and edited here. This file records the upstream commit they were last compared with, so a later fix of his can be pulled in by hand.

- **Repo:** `mattpocock/skills`, branch `main`
- **Sha:** `a4351dd`
- **Synced:** 2026-12-28

The copied skills are the ones listed in `COPIED_SKILLS` in [`scripts/upstream-check.sh`](scripts/upstream-check.sh), by their upstream names. `setup-matt-pocock-skills` is called `setup-skills` here, and `ask-matt` is `guide-me`, a rewrite; the rest keep their names. Each keeps its upstream bucket, except that `skills/in-progress/` there is `skills/work-in-progress/` here.

## When to sync

- **Each tagged Matt release.** Watch with `gh release list -R mattpocock/skills`.
- **On demand,** when something breaks or a new upstream skill looks worth a look.

A sync records Matt's `main` sha at that moment, not the release tag.

## How to sync

1. Run `bash scripts/upstream-check.sh`. It reads the sha above and reports, against Matt's current `main`:
   - the **copied skills diff:** what changed in the copied skills, and in the license and conventions they came with;
   - the **skill list:** upstream skills added or removed since the sha.

   It is report-only. It never edits this file and always exits 0. Pass a ref (`bash scripts/upstream-check.sh v1.3.1`) to compare from somewhere other than the recorded sha.
2. Edit each change worth having into the skill under `skills/` by hand, keeping this repo's own edits. Never install Matt's version over a copy: that would drop them.
3. Work through the checklist below. These are the judgement calls the script can't make.
4. Update the sha and date above, run `bash scripts/check.sh`, and commit them with the edited skills.

## Checklist

- [ ] Does a new upstream skill overlap one this repo has? To copy one in, credit it as [`CONTRIBUTING.md`](CONTRIBUTING.md#conventions) says, and add it to `COPIED_SKILLS`.
- [ ] Does the output of `setup-skills` still fit `code-quality` (`GLOSSARY.md`, ADRs, standards files) and `to-idea` (the `idea` role row in `triage-labels.md`)?
- [ ] Did a convention change (`AGENTS.md`, `.agents/invocation.md`) that this repo's skills should follow?
