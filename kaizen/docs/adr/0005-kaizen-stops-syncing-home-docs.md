# kaizen stops syncing home docs

The release that adds this ADR is the final sync.
It edits kaizen's templates one last time, to remove every reference to the commands and options it drops and every instruction to sync, and each home runs `kaizen home sync` once on it.
After that, kaizen's templates are frozen: no fix or change goes into them, and `kaizen home sync` is phased out, along with the prompts to run it.
Homes are set up and audited by the `setup-kaizen` skill, which presents what it finds and writes only what the user confirms.
`setup-kaizen` owns the home marker, its own Claude Code settings entries (the env variable that names the home, the git stash deny rule and the project directories), the `.gitignore` line for ticket worktrees, the hook entries in the hook config, the starter home overlay, the pointers in the `## Agent skills` block, `workflow-labels.md` and the workflow labels themselves.
The other synced docs stay as each home's own copies, as the final sync left them, until separate work decides where they go.

We chose this because sync is a deterministic writer wound around work that needs judgement.
Most syncs needed hand-made follow-up commits, every release rippled into every home as churn, and a CI drift check failed home builds for template changes the home didn't need.
An agent can reconcile a home's edits with the user, which ADR 0004 rejected only because a command couldn't.

This supersedes ADR 0004 and the part of ADR 0003 where a newer install prompts a sync.
ADR 0003's refusal of an install older than a home's synced version stays, since a home's copies may describe commands that install lacks.

## Considered Options

- **Keep syncing, with fixes going into the templates.**
  Rejected: each fix is a release every home must sync, with the churn above.

## Consequences

- After the final sync, a home's synced files no longer change with kaizen releases, so a fix to a workflow doc waits for the separate work, or is made by hand in each home.
- No kaizen command tells a user to run `kaizen home sync`.
- `kaizen home init` and `kaizen home sync` stay only until `setup-kaizen` has run on the existing homes; a follow-up removes them with the templates, and redefines **Synced file**, **Managed settings** and **Home setting**.
