# kaizen

The command-line tool that runs the deterministic parts of agent workflows for every project a home registers: the ticket and spec workflows, the leak check, issue links and the pre-commit hooks.
Its layout and constraints are in `docs/domain.md`, and its decisions in `docs/adr/`.
**Home**, **Project**, **Project registry**, **Leak check**, **Hook** and **Hook entry** are defined in the root `GLOSSARY.md`, which the skills share, and the decisions they follow are in the root `docs/adr/`.
kaizen's own leak check and its `kaizen hook` commands are its code, which goes with it in #369, not the skills' **Leak check** and **Hook**.

## Language

### Homes and projects

**Workflow labels**:
The GitHub labels the workflows and skills apply to issues (the triage roles, `idea`, `spec` and the `wayfinder:*` labels), which every project's repo holds with the colour and description kaizen sets.
`wontfix` is among them, with GitHub's default colour and description; GitHub's other default labels and Dependabot's are not.
_Avoid_: triage labels (for the whole set), standard labels

**Main checkout**:
A project's own clone at its registered path.
It may hold other sessions' uncommitted work.
_Avoid_: working copy, local repo

**Check command**:
The single command that runs everything a project's CI checks (tests, lint, types), declared in the project's registry page.
A project with nothing to run declares that explicitly.
_Avoid_: test command, test suite (when the whole check is meant)

### Ticket work

**Spec**:
A GitHub issue labelled `spec` that describes one change too large for a single PR, and whose sub-issues are its tickets.
All of its tickets merge into the default branch together, through one PR from its integration branch.
_Avoid_: epic, feature, PRD

**Domain-docs PR**:
The PR `kaizen spec publish` opens from the branch `spec-<N>-domain-docs`, holding the spec's glossary and ADR edits.
`kaizen ticket publish` waits for it to merge before creating the spec's tickets, since they cite those edits.
_Avoid_: docs PR, glossary PR, spec docs PR

**Ticket**:
One GitHub issue small enough to build in one ticket worktree.
A lone ticket ships through its own PR; a spec's ticket is integrated into that spec's integration branch instead.
_Avoid_: task, story, slice

**Ticket worktree**:
The worktree `kaizen ticket start` creates for one ticket or one docs change, on its own branch.
It is based on the project's remote default branch, or, for a ticket of a spec, on that spec's integration branch.
_Avoid_: agent worktree, scratch worktree (that is a command's temporary worktree)

**Base**:
The branch a ticket is built on and compared against: its spec's integration branch, or else the project's remote default branch.
_Avoid_: upstream, parent branch, target branch

**Docs change**:
A change to docs only, built without an issue.
It is built in a ticket worktree from the project's remote default branch, and may touch none of the project's declared code paths.
_Avoid_: docs ticket, issue-less ticket, docs PR

**Integration branch**:
The branch that collects every ticket of one spec, so that a single PR merges the whole spec into the project's default branch.
It lives on `origin`.
_Avoid_: feature branch, spec branch

**Integrate**:
To merge one finished ticket into its spec's integration branch, once the project's check command passes on the result.
_Avoid_: land, merge in

**Scratch worktree**:
A temporary worktree that one command creates and removes in the same run, such as the one an integration happens in.
Nobody edits it by hand.
_Avoid_: merge worktree, integration worktree, base worktree

**Frontier**:
The tickets of a spec that are ready to be picked up now: open, not blocked by an open issue (a ticket already integrated into the spec no longer blocks), not yet integrated, not already being worked in a ticket worktree, not assigned to anyone, and not marked for a human.
_Avoid_: next tickets, ready list

### Home docs

**Synced file**:
One of the agent docs the final sync left in a home, as kaizen's templates rendered them.
Each is now the home's own copy: kaizen no longer has the templates, and no kaizen command writes or checks the file (ADR 0005).
_Avoid_: vendored file, template, generated file

**Home overlay**:
The home's own notes for the rules only that home follows, beside the sidecar skill's rules.
No skill reads it; the term stays for the ADRs that name it (ADR 0004, ADR 0005).
_Avoid_: override, customisation, local patch

**Sidecar skill**:
A skill of our own, installed beside vendored skills, that carries the rules refining how a home runs them, without editing the vendored skills.
A home's agent docs point agents to it before they run the skills it refines.
_Avoid_: patch skill, wrapper skill, overlay skill

**Synced version**:
The kaizen release a home's `kaizen.toml` records as the one it was last synced with.
Every command refuses an install older than it (ADR 0003).
No kaizen command has written it since the final sync (ADR 0005).
_Avoid_: pin, home version
