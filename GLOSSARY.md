# Skills

The terms that more than one skill in this repo uses: the home the skills run from, the projects it registers and their check commands, the leak check and the commit hooks the skills carry.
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
The facts about each **Project** (where it lives, its GitHub repo, whether it is public, its check command), kept as one page per project in the **Home**'s `projects/` folder.
_Avoid_: project config, project list

**Check command**:
The single command that runs everything a **Project**'s CI checks (tests, lint, types), from its checkout's root.
The project's page in the **Project registry** records it, or declares that the project has nothing to run.
_Avoid_: test command, test suite (when the whole check is meant)

**Leak check**:
The agent's own review, before it commits, pushes, tags, merges or posts to a public **Project**, that the text names nothing private from the **Home**.
_Avoid_: leak grep, public-repo check

### Hooks

**Hook**:
A small script a skill carries, such as those in `comments-backpressure` and `pocock-sidecar`, which a repo copies in and runs from that copy through its pre-commit config on each commit.
_Avoid_: pre-commit script, check (a check command is something else)

**Hook entry**:
One **Hook**'s stanza in the `repo: local` item of a repo's pre-commit config, which runs the repo's copy of the script.
_Avoid_: hook config (that is the whole file), hook manifest
