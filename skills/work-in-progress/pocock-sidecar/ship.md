# Ship: sidecar notes

Shipping a ticket or a docs change means commit, push and open a PR: work lands through a PR, never straight on the default branch, and the PR is the hand-off.
A spec's ticket never ships: its implementer commits and reports done, and the orchestrator integrates it, as [implement-spec.md](implement-spec.md) says.

Once the work is committed, the PR opens only when the project's check command passed from the worktree's root, as **Commit** in [implement.md](implement.md) says.

Write the body with the Skill tool's "pr", to a file outside the worktree.
Add `Closes #<N>` to it for a ticket, and nothing for a docs change.
The title names the change, not the problem the issue names.
Push the branch without force, and open the PR against the default branch from that body file.

Hand the PR URL to the user.
Leave the PR's checks to the user unless they ask you to wait for them.

## After review fixes

Commit, pass the check again, and push without force.
When the change grew, update the body file and send it with `gh pr edit -R <owner>/<repo> <PR> --body-file <file>`.
