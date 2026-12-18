# Finish: sidecar notes

Clean up after a ticket's PR merged, after a spec's PR merged, or when the user drops a ticket.
Work from the project's main checkout, and report each worktree, branch and checkout you changed, and each one you left with its reason.

## The shared hook

Every worktree shares one pre-commit hook, `$(git rev-parse --git-common-dir)/hooks/pre-commit`.
Before you remove any worktree, read the hook's `INSTALL_PYTHON=` line.
When that interpreter lives inside the worktree, stop: reinstall the hook from the main checkout's environment (such as `uv run pre-commit install` there) first, or every commit fails once the worktree is gone.

## Sweep: when the user reports PRs merged

Finish every ticket worktree whose PR merged, in every repo the merges touched, not only the PRs just named.
An agent that ships a ticket usually ends before the user merges it, so nobody else finishes its worktree, and stale worktrees and local branches pile up.
`git -C <repo> worktree list` shows each repo's worktrees; leave each one with no merged PR.
A spec's ticket worktrees are not swept: integrating a ticket removes its worktree, and a merged spec finishes as below.

## Finish a ticket

Remove a ticket's worktree and local branch only when all of these hold:

- a merged PR has the ticket's branch as its head (`gh pr list --head <branch> --state merged --json number,headRefOid`);
- `git -C <worktree> status --porcelain` prints nothing;
- the branch head is the PR's `headRefOid` or an ancestor of it. The merged branch may be gone from `origin`, so fetch the PR's head first with `git fetch origin pull/<PR>/head`;
- the shared hook does not run from inside the worktree.

Otherwise leave the worktree as it is, and report the extra work so the user can ship or drop it.
Then remove the worktree without force, delete the local branch with `git branch -D` (a squash or rebase merge makes `-d` refuse it), and prune with `git fetch --prune origin`.
Delete only local branches: the remote branch is left to GitHub and the user.

Fast-forward the main checkout with `git -C <repo> merge --ff-only -m "Fast-forward" origin/<default>` only when it is on the default branch, `git status --porcelain` prints nothing there, and it has no commits that `origin/<default>` lacks.
Otherwise, or when git refuses, leave it and say why.

## Abandon a ticket

When the user drops a ticket unmerged, confirm with them first that its uncommitted and unpushed work may go.
Then check the shared hook, remove the worktree (with `--force` only for uncommitted work the user agreed to drop), and delete its local branch with `git branch -D`.
Nothing on `origin` changes; when the ticket has an open PR, tell the user so they can close it.

## Finish a spec

After the user says the spec PR merged:

1. Confirm that the PR from `spec-<S>` merged.
2. Delete a local `spec-<S>` only when the PR holds its commits and no worktree has it checked out.
3. Prune with `git fetch --prune origin`.
4. Fast-forward the main checkout as **Finish a ticket** says.
