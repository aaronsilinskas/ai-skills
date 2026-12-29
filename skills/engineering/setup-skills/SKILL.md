---
name: setup-skills
description: "Configure this repo for the engineering skills: set up its issue tracker, labels, and domain doc layout. Run once before first use of the other engineering skills."
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

# Setup Skills

Scaffold the per-repo configuration that the engineering skills assume:

- **Issue tracker**: where issues live (GitHub by default; local markdown is also supported out of the box)
- **Labels**: this repo's names for the triage, `idea` and `wayfinder` labels
- **Domain docs**: where `GLOSSARY.md` and ADRs live, and the consumer rules for reading them

## Process

### 1. Explore

Look at the current repo to understand its starting state. Read whatever exists; don't assume:

- `git remote -v` and `.git/config`: is this a GitHub repo? Which one?
- `AGENTS.md` and `CLAUDE.md` at the repo root: does either exist? Is there already an `## Agent skills` section in either?
- `GLOSSARY.md` and `GLOSSARY-MAP.md` at the repo root, and the legacy `CONTEXT.md` / `CONTEXT-MAP.md`. If a legacy file exists and is a glossary of domain terms (not, say, the agent context file `CLAUDE.md` links to), offer to `git mv` it to its `GLOSSARY` name and rewrite those names in `docs/agents/domain.md`.
- `docs/adr/` and any `src/*/docs/adr/` directories
- `docs/agents/`: does this skill's prior output already exist? Note the names an existing `triage-labels.md` gives the roles, whatever its table's shape.
- `.scratch/`: a sign that a local-markdown issue tracker convention is already in use
- [Bounded contexts](https://martinfowler.com/bliki/BoundedContext.html), in the DDD sense. Almost every repo has just one.

### 2. Present findings and ask

Summarise what's present and what's missing. Then take the sections in order. One section, one answer, then the next.

Lead each section with the recommended answer so the user can accept it in a word. Give a one-line explainer only when the choice genuinely branches; skip the section entirely when exploration already settled it (such as Section C when there's only one bounded context).

**Section A: Issue tracker.**

> Explainer: The issue tracker is where the skills read and write this repo's issues. Pick the place you already track work.

Default posture: these skills were designed for GitHub. If a `git remote` points at GitHub, propose that. If a `git remote` points at GitLab (`gitlab.com` or a self-hosted host), propose GitLab. Otherwise (or if the user prefers), offer:

- **GitHub**: issues live in the repo's GitHub Issues (uses the `gh` CLI)
- **GitLab**: issues live in the repo's GitLab Issues (uses the [`glab`](https://gitlab.com/gitlab-org/cli) CLI)
- **Local markdown**: issues live as files under `.scratch/<feature>/` in this repo (good for solo projects or repos without a remote)
- **Other** (Jira, Linear, etc.): ask the user to describe the workflow in one paragraph; the skill will record it as freeform prose

Record the choice in `docs/agents/issue-tracker.md`. The GitHub and GitLab templates carry a "PRs as a request surface" flag, defaulted **off**. Leave it off: a user who wants external PRs in the triage queue can flip the flag in the file later.

A GitHub or GitLab tracker needs a reachable repo. When the user picks one and no `git remote` points at that host, get the repo URL from them and wire it up (`git init` if needed, `git remote add origin <url>`) before going further. Done when `gh repo view` / `glab repo view` prints the project from inside this directory; if it can't, stop and tell the user what's missing.

**Section B: Labels.** Ask exactly one question:

> Do you want to keep the default label names? (recommended: **yes**)

The defaults are in [triage-labels.md](./triage-labels.md). When the repo's own `triage-labels.md` already renames some, ask whether to keep its names instead. On **no**, usually because the tracker already uses other names (e.g. `bug:triage` for `needs-triage`), collect the user's names for the triage roles and `idea`, so the skills apply existing labels instead of duplicates. The `wayfinder:*` names are fixed.

**Section C: Domain docs.** Default to **single-context** (one `GLOSSARY.md` + `docs/adr/` at the repo root). This fits almost every repo; write it without asking.

Offer **multi-context** (a root `GLOSSARY-MAP.md` pointing to per-context `GLOSSARY.md` files) only when exploration found several bounded contexts. Then confirm which layout they want.

### 3. Confirm and edit

Show the user a draft of:

- The `## Agent skills` block to add to whichever of `CLAUDE.md` / `AGENTS.md` is being edited (see step 4 for selection rules)
- The contents of `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, and `docs/agents/triage-labels.md`, as a diff where the file exists
- On GitHub or GitLab, the labels the tracker lacks, which step 4 creates. Read its whole label list: `gh` and `glab` return 30 by default

Let them edit before writing.

### 4. Write

**Pick the file to edit:**

- If either file already has an `## Agent skills` block, update that block in place and leave the sections around it alone.
- Else if only `AGENTS.md` exists, or `CLAUDE.md` is just an `@AGENTS.md` import or a symlink to it, edit `AGENTS.md`.
- Else if `CLAUDE.md` exists, edit it.
- If neither exists, ask the user which one to create.

The block:

```markdown
## Agent skills

### Issue tracker

[one-line summary of where issues are tracked]. See `docs/agents/issue-tracker.md`.

### Triage labels

[one-line summary of the labels]. See `docs/agents/triage-labels.md`.

### Domain docs

[one-line summary of layout: "single-context" or "multi-context"]. See `docs/agents/domain.md`.
```

On GitLab, end the `### Issue tracker` summary with: "Write merge request (MR) descriptions with the `pr` skill."

On GitHub or GitLab, create each label in [labels.json](./labels.json) that the tracker lacks, under this repo's name for it, with the colour and description given there (`glab` wants a `#` before the colour). Leave every label that already exists as it is, so never pass `--force`. Tell the user about each label that couldn't be created.

Then write the docs files. Start a new file from its seed below. In a file that exists, change only what this run's answers change, and keep the repo's own notes and settings. Start it again from the seed only when the user switches trackers (`issue-tracker.md` alone) or restarts from scratch.

- [issue-tracker-github.md](./issue-tracker-github.md): GitHub issue tracker
- [issue-tracker-gitlab.md](./issue-tracker-gitlab.md): GitLab issue tracker
- [issue-tracker-local.md](./issue-tracker-local.md): local-markdown issue tracker
- [triage-labels.md](./triage-labels.md): label mapping. Redraw an existing one in this table's shape, keeping the repo's triage and `idea` names
- [domain.md](./domain.md): domain doc consumer rules + layout

For "other" issue trackers, write `docs/agents/issue-tracker.md` from scratch using the user's description.

### 5. Done

Tell the user the setup is complete, and to commit and merge these files: `/implement` works in a fresh worktree of the default branch, which lacks them until then. Mention they can edit `docs/agents/*.md` directly later; re-running this skill is only necessary to switch issue trackers, create missing labels, or restart from scratch.
