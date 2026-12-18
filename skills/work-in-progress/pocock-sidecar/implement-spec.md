# implement-spec: sidecar notes

Refinements to the `implement-spec` skill, for its orchestrator.
Read [implement.md](implement.md) too: its notes on running checks, the review base and review findings hold here, and the implementer briefs point into it.

The integration branch is `spec-<S>` on `origin`, for spec `<S>`, and it moves only through the steps below.
Implementers build, test and commit inside their ticket worktree, and nothing more: they never push, open a PR or merge.
The orchestrator runs every step that changes `origin`.

An orchestrator running as a sub-agent keeps its turn open while any implementer runs, and waits on their handbacks with Monitor.
Its turn ends only after the last ticket is integrated, since ending it forces its own handback.

## The main checkout is not the integration base

The main checkout may hold unrelated uncommitted work, and its default branch may lag `origin` until a finish fast-forwards it after a merge.
Implementers work from the integration branch on `origin`, so read repo files in the ticket's own worktree, not from the main checkout:
an uncommitted draft in the checkout looks committed when read from disk.
Ticket worktrees share refs, and each integration fetches, so `origin/spec-<S>` moves under every running ticket as others integrate, while the worktree's own commits stay put.

The same holds for reads outside a ticket.
A read-only audit, and any repo evidence cited in an issue, reads the default branch on `origin`, never the main checkout's working tree, or it may cite stale code or plan work that has already merged.
Fetch first, then read with `git -C <repo> show origin/<default>:<path>` and `git -C <repo> grep <pattern> origin/<default>`, or read in a fresh worktree from `origin/<default>`, as the **Start** note in [implement.md](implement.md) makes.

## Start the integration branch (skill step 3)

From the project's main checkout, with one push:

```sh
git fetch origin
git push origin origin/<default>:refs/heads/spec-<S>
```

It puts `spec-<S>` on `origin` at the tip of the default branch, adding no commit, so a hook or permission rule that reviews each push can approve this one in advance.
Start no ticket worktree until it exists.
The skill's draft PR waits for the first integration, as step 3 says; **The spec PR** below says how to open it.

## One ticket worktree per implementer (skill step 4)

Launch implementers without `isolation: "worktree"`: isolation confines an agent's writes and git commands to its own worktree, so a ticket worktree made for it is unusable.
Instead start each ticket's worktree yourself, from the project's main checkout, and hand the implementer its path:

```sh
git fetch origin
git worktree add -b spec-<S>-fix-<N>-<slug> .claude/worktrees/spec-<S>-fix-<N>-<slug> origin/spec-<S>
```

It goes where the **Start** note in [implement.md](implement.md) says, and starts from the integration branch, so the implementer has nothing to reset.
Start a ticket only once each of its blockers is integrated, as **Work the frontier** below says, unless starting early is intended.
Tell the implementer to work only inside that path and to report done in its handback once its work is committed there.
The skill's "merges the integration branch tip into its own branch before reporting done" is dropped: a refused integration is the only thing that starts a conflict fix.

Each implementer brief also:

- points to the **Seams** note in [implement.md](implement.md), which settles the seams `tdd` asks the user to confirm, since an implementer cannot reach the user;
- points to the **Comparing against the base** and **A failing test outside the change** notes there, which settle a failing test on the ticket and its base, and to **The review base** and **Review findings**;
- points to **A no-op run is not evidence** there, so the write path runs on a scratch copy of the real data and the report names that run;
- says to read repo files in its ticket worktree, as **The main checkout is not the integration base** above explains;
- says never to run `pre-commit install` in the worktree, as the **Start** note there explains.

A ticket that adds a rule to the check command or a hook must pass it across the whole integration branch (`origin/<default>...spec-<S>`), not just on the ticket's diff.
The integration runs the check command across that whole branch.
Integrate that ticket first, or put its rule in the brief of every ticket integrated before it.

## Work the frontier (skill steps 4 and 6)

Track the integrated tickets yourself: keep a list, and add each ticket once its integration is pushed.
Read each ticket's blockers with `gh`, as the project's issue-tracker docs say.
A blocker integrated into `spec-<S>` counts as done, though its issue stays open until the spec PR merges.
The frontier is every ticket not yet started whose blockers are all done; launch an implementer on each, and leave a ticket that waits on a person for the user.

## Integrate a finished ticket (skill step 5)

When an implementer reports done, first check any **flaky** or **pre-existing** verdict in its report: rerun each test command it quotes, on the ticket and on its base, and confirm the same verdict.
The integration runs the check command, so a flaky test there stops the merge.
File each confirmed one as its own issue; a verdict that doesn't hold up goes back to the implementer as **caused**.
Settle each finding the report marks **blocking** (one where following the spec drops an existing guarantee) before integrating: fix it in the ticket, or ask the user to change the spec.

Then integrate inline, not through a merger sub-agent.
The check command is the `check` key of the project's page in the home's `projects/`.
When the page has no `check` key, ask the user for the command before the first integration: the merge needs one, and `none` must be a choice.

1. Run `git fetch origin`, then stop before any change when `git -C <worktree> status --porcelain` prints anything, or the ticket branch has no commits ahead of `origin/spec-<S>`.
2. Add a scratch worktree with `git worktree add --detach <scratch> origin/spec-<S>`, and in it run `git merge --no-ff <ticket branch>`.
   On a conflict, run `git merge --abort` and note the conflicting files.
3. Run the check command from the scratch worktree's root, unless it is `none`.
4. Push only when the merge and the check passed: `git -C <scratch> push origin HEAD:spec-<S>`, without force.
   When origin's `spec-<S>` moved since the fetch, the push is refused: that is a push race.
5. Remove the scratch worktree whatever happened.
   After a push, also remove the ticket worktree (after checking the shared hook, as the **Start** note in [implement.md](implement.md) says) and delete its local branch with `git branch -D`.

Hard rules: push to `spec-<S>` only a merge that passed the check, and never push the ticket branch.
The integration does not run the leak check: in a repo with the leak-check hook installed, each ticket commit already passed it, and a merge commit adds no text.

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

Open the skill's draft PR after the first integration, from the project's main checkout:

1. Call the Skill tool with "pr", and write the body to a file outside the project. It ends with one `Closes #<N>` line for the spec and one for each integrated ticket.
2. In a public project, call the Skill tool with "leak-check", run its `text` script on the body file, and on the title through stdin, and fix every finding.
3. Run `gh pr create --draft --base <default> --head spec-<S> --title "<title>" --body-file <file>`.

Hand the PR URL to the user.
Each time a ticket is integrated, add its `Closes` line to the body file and update the PR with `gh pr edit spec-<S> --body-file <file>`.
At step 8, rewrite the body the same way, keeping every `Closes` line, and check it with the `text` script before `gh pr edit` sends it.
Check each review report with the `text` script too before `gh pr comment` posts it, then mark the PR ready with `gh pr ready spec-<S>`.
Don't wait on the PR's checks unless the user asks, as [implement.md](implement.md) says.
Before the PR merges, verify that the spec's acceptance criteria are met, and report any that are not.

## Finish (skill step 9)

Integration already removed every ticket worktree, so the skill's cleanup waits for the merge.
After the user says the PR merged, finish `spec-<S>` from the project's main checkout as the **Finish** note in [implement.md](implement.md) finishes a ticket, with no worktree to remove: confirm the PR from `spec-<S>` merged, delete a local `spec-<S>` only when the PR holds its commits and no worktree has it checked out, prune, and fast-forward the main checkout.
