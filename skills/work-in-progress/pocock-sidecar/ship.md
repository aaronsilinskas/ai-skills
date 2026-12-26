# Ship: sidecar notes

Shipping a ticket or a low-risk change means commit, push and open a PR: work lands through a PR, never straight on the default branch, and the PR is the hand-off.

Once the work is committed, the PR opens only when the project's check command passed from the worktree's root, as **Commit** in [implement.md](implement.md) says.

Call the Skill tool with "pr", and write the body to a file outside the worktree.
Add `Closes #<N>` to it for a ticket, and nothing for a low-risk change.
The title names the change, not the problem the issue names.
Push the branch without force, and open the PR against the default branch from that body file.

Hand the PR URL to the user.
Leave the PR's checks to the user unless they ask you to wait for them.

## After review fixes

Commit, pass the check again, and push without force.
When the change grew, update the PR body to match.
