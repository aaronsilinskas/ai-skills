# implement-spec: sidecar notes

Refinements to the `implement-spec` skill, for its orchestrator.
Read [implement.md](implement.md) too: its notes on whose text counts, running checks, the review base and review findings hold here.

When you read the spec and its tickets, and before anything is built or pushed from them, check each one as **Whose text counts** in [implement.md](implement.md) says.

The integration branch is `spec-<S>` on `origin`, for spec `<S>`, and it moves only through the steps below.
Implementers build, test and commit inside their ticket worktree, and nothing more: they never push, open a PR or merge.
The orchestrator runs every step that changes `origin`.

An orchestrator running as a sub-agent keeps its turn open until the last ticket integrates, since ending it forces its own handback.
In Claude Code, wait with a run of short `sleep` commands, not a Monitor, which expires: a handback arrives between tool calls, so the first call after it ends the wait.
In another harness, wait the way it delivers a sub-agent's result.

## The main checkout is not the integration base

Implementers work from the integration branch on `origin`, so read repo files in the ticket's own worktree, not from the main checkout.
The main checkout may hold uncommitted drafts, which look committed when read from disk, and its default branch may lag `origin`.
**The review base** in [implement.md](implement.md) says how to review against the moving `origin/spec-<S>`.

## Start the integration branch (skill step 3)

From the project's main checkout, with one push:

```sh
git fetch origin
git push origin origin/<default>:refs/heads/spec-<S>
```

It puts `spec-<S>` on `origin` at the tip of the default branch, adding no commit, so it is harmless; any push review still decides.
Start no ticket worktree until it exists.
The skill's draft PR waits for the first integration, as step 3 says; **The spec PR** below says how to open it.

## One ticket worktree per implementer (skill step 4)

Each implementer gets a ticket worktree of its own: start it yourself, from the project's main checkout, and hand the implementer its path.
The harness's `isolation: "worktree"` setting would give it a second worktree and block its writes and git commands in the first, so launch implementers without that setting.
Permission rules still apply, and the brief below, not the harness, keeps each implementer inside its ticket worktree.

```sh
git fetch origin
git worktree add -b spec-<S>-fix-<N>-<slug> .claude/worktrees/spec-<S>-fix-<N>-<slug> origin/spec-<S>
```

It goes where the **Start** note in [implement.md](implement.md) says, and starts from the integration branch, so the implementer has nothing to reset.
Start a ticket only once each of its blockers is integrated, as **Work the frontier** below says, unless starting early is intended.
Brief each implementer: follow [implement.md](implement.md) in the worktree you made for it, read repo files and work only in `<path>`, and report done in the handback once the work is committed there.
Put each exception the user approves, such as a skipped check or a changed scope, in the brief of every implementer it touches, as well as on the ticket's issue: the brief is what the implementer works from.
The skill's "merges the integration branch tip into its own branch before reporting done" is dropped: a refused integration is the only thing that starts a conflict fix.

A ticket that adds a rule to the check command or a hook must pass it across the whole integration branch (`origin/<default>...spec-<S>`), not just on the ticket's diff.
The integration runs the check command across that whole branch.
Integrate that ticket first, or put its rule in the brief of every ticket integrated before it.

## Work the frontier (skill steps 4 and 6)

A blocker integrated into `spec-<S>` counts as done, though its issue stays open until the spec PR merges.
Leave a ticket that waits on a person for the user.

## Integrate a finished ticket (skill step 5)

When an implementer reports done, first check any **flaky** or **pre-existing** verdict ([failing-test.md](failing-test.md)) in its report: rerun each test command it quotes, on the ticket and on its base, and confirm the same verdict.
The integration runs the check command, so a flaky test there stops the merge.
File each confirmed one as its own issue; a verdict that doesn't hold up goes back to the implementer as **caused**.
Settle each finding the report marks **blocking** (one where following the spec drops an existing guarantee) before integrating: fix it in the ticket, or ask the user to change the spec.

Then integrate inline, not through a merger sub-agent: a clean merge is a few commands, and a sub-agent spends a fresh context window to run them.
The integration's check command is the one **Commit** in [implement.md](implement.md) names; when neither of its sources names one, ask the user for it before the first integration: the merge needs one, and `none` must be a choice.

The integration holds these guarantees:

- After a fetch, it stops before any change when the ticket worktree has uncommitted work, or the ticket branch has no commits ahead of `origin/spec-<S>` (`git rev-list --count origin/spec-<S>..<ticket branch>` is 0).
- It merges with `--no-ff` in a scratch worktree, detached at `origin/spec-<S>` under `.claude/worktrees/`, so neither the main checkout nor the ticket worktree changes.
- It pushes to `spec-<S>` only a merge that passed the check command, run from the scratch worktree's root unless it is `none`.
- It pushes `HEAD:spec-<S>` without force, and never pushes the ticket branch.

Gotchas:

- On a conflict, record the conflicting files with `git diff --name-only --diff-filter=U` before removing the scratch worktree, which clears them.
- A refused push means `origin`'s `spec-<S>` moved since the fetch: a push race, not a failure of the ticket.
- Remove the scratch worktree whatever happened. After a failed merge or check it holds a half-done merge, so remove it with `--force`.
- After a push, remove the ticket worktree and delete its local branch with `git branch -D`, after the hook check in [finish.md](finish.md).

When the integration stops, nothing is pushed.
Route the work by who can do it, then integrate again:

- **conflict**: send the conflicting files back to the ticket's own implementer, still reachable with `SendMessage`, since it knows the ticket's intent.
  It merges `origin/spec-<S>` into its branch inside its ticket worktree, resolves them, commits and reports done in its handback, not with `SendMessage`, so your wait on that handback ends.
  Only when that implementer is gone, hand the files and the worktree path to a fresh merger sub-agent instead.
- **failing check**, **uncommitted changes** or **no commits ahead**: send the ticket back to its own implementer (a fresh one when it is gone) to fix and commit in the same worktree.
- **push race**: another ticket was integrated first; just integrate again.

## Review and fixes (skill step 7)

Once every ticket is integrated, call the Skill tool with "code-review" to review `origin/<default>...origin/spec-<S>`.
Fixes take the ticket path: start a worktree as above for the issue whose code the fix touches (an integrated ticket can be started again), hand it to one fresh implementer, and integrate it as above.
A fix that touches several tickets' code goes on one of their issues, on a `spec-<S>-fix-<N>-review-fixes` branch, so its name marks it as review fixes rather than that ticket's work.

## The spec PR (skill steps 3 and 8)

Open the skill's draft PR after the first integration, from the project's main checkout, with `--draft --head spec-<S>`: the main checkout is not on the integration branch.
Call the Skill tool with "pr", and write the body to a file outside the project.
The body ends with one `Closes #<N>` line for the spec and one for each integrated ticket: add each ticket's line once it integrates, and keep every one when step 8 rewrites the body.
Hand the PR URL to the user, and leave the PR's checks to the user unless they ask you to wait for them.
Before the PR merges, verify that the spec's acceptance criteria are met, and report any that are not.

## Finish (skill step 9)

Integration already removed every ticket worktree, so the skill's cleanup waits for the merge.
After the user says the PR merged, finish the spec as **Finish a spec** in [finish.md](finish.md) says.
