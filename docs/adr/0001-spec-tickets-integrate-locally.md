# Spec tickets integrate locally behind a check, with no per-ticket PRs

A spec's tickets are merged into its integration branch on the user's machine, one at a time in a scratch worktree, and the integration branch is pushed only after the project's check command passes on the merged result.
Ticket branches are never pushed, and no ticket gets its own PR or CI run.
Each ticket is reviewed in its worktree before it is integrated, and the whole integration branch is reviewed at the end.
Where the project closes work through PRs, a single PR merges the spec into the default branch, and CI runs on it.
The `implement-spec` skill carries this decision in its steps, which an agent follows with no script.

We chose this for two reasons.
CI reports only after a push, and an integration branch with no PR may get no CI at all, so the local check is the gate that keeps every push green.
And per-ticket PRs cost a push, a PR and remote-branch cleanup for each ticket, for review that already happens locally.

## Considered Options

- **Per-ticket PRs into the integration branch.**
  Rejected: CI and review per ticket, but every ticket adds remote state to create and clean up, and each ticket is already reviewed locally, then again as part of the whole spec.
- **Pushing ticket branches as a backup, merging locally.**
  Rejected: the remote branches need cleaning up and add nothing the integration branch doesn't already hold once a ticket is integrated.

## Consequences

- Lone tickets and spec tickets take different paths: a lone ticket ships through its own PR, while a spec's ticket stops at its commit and the orchestrator integrates it.
- Every project needs a check command that runs in a fresh worktree, or must declare explicitly, in its own agent docs, that it has none.
