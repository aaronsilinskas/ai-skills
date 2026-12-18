# Ship: sidecar notes

Shipping a ticket or a docs change means commit, push and open a PR: work lands through a PR, never straight on the default branch, and the PR is the hand-off.
A spec's ticket never ships: its implementer commits and reports done, and the orchestrator integrates it, as [implement-spec.md](implement-spec.md) says.

Once the work is committed, the PR opens only when:

- the project's check command passed from the worktree's root, as **Commit** in [implement.md](implement.md) says;
- the leak check passed on the worktree: call the Skill tool with "leak-check" and run its `checkout` script there. It passes a private project with a message; in a public one, fix every finding and commit;
- in a public project, the leak check's `text` script passed on the PR body file, and on the title through stdin.

Write the body with the Skill tool's "pr", to a file outside the worktree.
Add `Closes #<N>` to it for a ticket, and nothing for a docs change.
The title names the change, not the problem the issue names.
Push the branch without force, and open the PR against the default branch from that body file.

Hand the PR URL to the user.
When the home's `AGENTS.md` turns the auto-merge skill on, call the Skill tool with "auto-merge" for the new PR; otherwise the user merges it.
Leave the PR's checks to the user unless they ask you to wait for them.

## After review fixes

Commit, pass the check and the `checkout` leak check again, and push without force.
When the change grew, update the body file, pass the `text` script on it, and send it with `gh pr edit -R <owner>/<repo> <PR> --body-file <file>`.
When the auto-merge skill is on, call it again after each push: a push can move the PR to a level that may not auto-merge.
