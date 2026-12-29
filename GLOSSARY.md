# Skills

The terms that more than one skill in this repo uses: the home the skills run from, the projects it registers, a project's check command, the leak check, the risk levels a change is placed at, and the commit hooks the skills carry.
Decisions that govern them are in `docs/adr/`.

## Language

### Homes and projects

**Home**:
A git repo where agent sessions start.
It holds the **Project registry** and the agent docs those sessions follow.
_Avoid_: workspace, hub

**Project**:
A repo that sessions started in a **Home** work on: one listed in that home's **Project registry**, the home itself included.
_Avoid_: target repo, project repo

**Project registry**:
The facts about each **Project** (where it lives, its GitHub repo, whether it is public), kept per project in the **Home**.
_Avoid_: project config, project list

**Check command**:
The single command that runs everything a **Project**'s CI checks (tests, lint, types), from its checkout's root.
The project's own `AGENTS.md` (or `CLAUDE.md`), or a doc it points to, records it, or declares that the project has nothing to run.
_Avoid_: test command, test suite (when the whole check is meant)

**Leak check**:
The agent's own review, before it commits, pushes, tags, merges or posts to a public **Project**, or to a repo the **Home** has no page for, that the text names nothing private from the **Home**.
_Avoid_: leak grep, public-repo check

### Risk

**Risk level**:
How much harm a change could do if it is wrong: **Low risk**, **Medium risk** or **High risk**.
The agent judges it from whether the change is a **One-way door** or a **Two-way door**, from its **Blast radius**, from whether an **Outsider** wrote any of it, and from whether it has an open "Failed" criterion, and the highest level any input sets wins.

**Low risk**:
A **Two-way door** that could harm no user if it is wrong, such as notes, a wiki page, a verified **Refactor**, or a re-vendor byte-identical to a merged commit of its source, with that commit in the lock file and a source that is not an **Outsider**'s.

**Medium risk**:
A **Two-way door** that could harm some users until it is reverted.

**High risk**:
A **One-way door**, a change that brings in anything an **Outsider** wrote, a change with an acceptance criterion that a review graded "Failed" and that neither a fix nor the user's change to the spec has cleared, or a change whose claims the agent can't verify, including any criterion listed as "Not verified".

**Outsider**:
Someone who is not an owner, member or collaborator of the repo a PR targets, or, for a re-vendor, a source repo the user can't push to.

**One-way door**:
A change that is destructive or hard to reverse.

**Two-way door**:
A change that is cheap to roll back.

**Blast radius**:
The users who could be harmed if a change is wrong: people, and the systems that call, import or vendor the **Project**, judged by the behaviour they see, never by file paths or repo boundaries.
_Avoid_: scope, reach

**Refactor**:
A change to how code is organised, never to what it does.
_Avoid_: cleanup, when behaviour changes

### Hooks

**Hook**:
A rule a skill carries that a repo enforces on each commit through its pre-commit config, either from a copy of the skill's script or from the config alone.
_Avoid_: pre-commit script, check (a check command is something else)

**Hook entry**:
One **Hook**'s stanza in the `repo: local` item of a repo's pre-commit config.
_Avoid_: hook config (that is the whole file), hook manifest
