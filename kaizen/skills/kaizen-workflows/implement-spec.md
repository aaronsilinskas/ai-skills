# implement-spec: kaizen notes

kaizen's refinements to the `implement-spec` skill. Where a note here differs from the skill, follow the note.

The spec's git lifecycle is `kaizen spec start`, `kaizen ticket start --spec`, `kaizen spec integrate`, `kaizen spec ship` and `kaizen spec finish`, run from the project's root.
Run each as [implement.md](implement.md) says to run `kaizen`; the integration branch moves only through them.

Implementers build, test and commit inside their ticket worktree, and nothing more: they never push, open a PR or merge. The orchestrator runs every `kaizen spec` command.

An orchestrator running as a sub-agent keeps its turn open while any implementer runs, and waits on their handbacks with Monitor.
Its turn ends only after the last ticket is integrated, since ending it forces its own handback.

## The main checkout is not the integration base

The main checkout may hold unrelated uncommitted work, and its default branch may lag `origin` until a `finish` command fast-forwards it after a merge; no other `kaizen` command changes it.
Implementers work from the integration branch on `origin`, so read repo files in the ticket's own worktree, not from the main checkout:
an uncommitted draft in the checkout looks committed when read from disk.
Ticket worktrees share refs, and each `kaizen spec integrate` fetches, so `origin/spec-<N>` moves under every running ticket as others integrate, while the worktree's own commits stay put.

The same holds for reads outside a ticket.
A read-only audit, and any repo evidence cited in an issue, reads the default branch on `origin`, never the main checkout's working tree, or it may cite stale code or plan work that has already merged.
Fetch first, then read with `git -C <repo> show origin/<default>:<path>` and `git -C <repo> grep <pattern> origin/<default>`, or read in a fresh worktree from `origin/<default>`, as `kaizen ticket start` makes.

## Start the integration branch (skill step 3)

```sh
kaizen spec start <N>
```

It pushes `spec-<N>` to `origin` at the tip of `origin`'s default branch, adding no commit, so a hook or permission rule that reviews each push can approve this one in advance.
`kaizen ticket start --spec` refuses until `spec-<N>` exists on `origin`, so no implementer can start before it does.

There is no draft PR: `kaizen spec ship` opens the PR, ready for review, once the review is done.

## One ticket worktree per implementer (skill step 4)

Launch implementers without `isolation: "worktree"`: isolation confines an agent's writes and git commands to its own worktree, so the ticket worktree `kaizen ticket start` makes is unusable to it.
Instead start each ticket's worktree yourself and hand the implementer its path:

```sh
kaizen ticket start <project> <issue> --spec <N>
```

It warns about each open blocker not yet integrated into `spec-<N>`, naming it, and starts the ticket anyway; integrate the blocker first unless starting early is intended.
Tell the implementer to work only inside that path and to report done in its handback once its work is committed there.
The skill's "merges the integration branch tip into its own branch before reporting done" is dropped: a refused `integrate` is the only thing that starts a conflict fix.

Each implementer brief also:

- points to the **Seams** note in [implement.md](implement.md), which settles the seams `tdd` asks the user to confirm, since an implementer cannot reach the user;
- points to the **Comparing against the base** and **A failing test outside the change** notes there, which settle a failing test on the ticket and its base, and to **Review findings**;
- points to **A no-op run is not evidence** there, so the write path runs on a scratch copy of the real data and the report names that run;
- says to read repo files in its ticket worktree, as **The main checkout is not the integration base** above explains;
- allows the `--dry-run` form of any `kaizen` command, which runs only queries, and any dry-run recipe the home overlay gives.

A ticket that adds a rule to the check command or a hook must pass it across the whole integration branch (`origin/<default>...spec-<N>`), not just on the ticket's diff.
`integrate` runs the check command across that whole branch.
Integrate that ticket first, or put its rule in the brief of every ticket integrated before it.

## Work the frontier (skill steps 4 and 6)

Work the frontier with `kaizen spec status <N>`, run from the project's root.
It prints every ticket with its blockers, integration and ticket worktree, then the **frontier** to launch implementers on, and the held tickets that wait on a person.

## Integrate a finished ticket (skill step 5)

When an implementer reports done, first check any **flaky** or **pre-existing** verdict in its report: rerun each test command it quotes, on the ticket and on its base, and confirm the same verdict.
`integrate` runs the check command, so a flaky test there refuses the merge.
File each confirmed one as its own issue; a verdict that doesn't hold up goes back to the implementer as **caused**.
Settle each finding the report marks **blocking** (one where following the spec drops an existing guarantee) before integrating: fix it in the ticket, or ask the user to change the spec.
Then integrate inline:

```sh
kaizen spec integrate <worktree>
```

A refusal names its fix; route the work by who can do it, then rerun `integrate`:

- **Conflict**: send the named files back to the ticket's own implementer, still reachable with `SendMessage`, since it knows the ticket's intent.
  It follows the fix inside its ticket worktree, commits and reports done in its handback, not with `SendMessage`, so your wait on that handback ends.
  Only when that implementer is gone, hand the files and the worktree path to a fresh merger sub-agent instead.
- **Failing check**, **uncommitted changes** or **no commits ahead**: send the ticket back to its own implementer (a fresh one when it is gone) to fix and commit in the same worktree.
- **Push race**: another ticket was integrated first; just rerun.

## Review and fixes (skill step 7)

Once every ticket is integrated, run `code-review` over `origin/<default branch>...origin/spec-<N>`.
Fixes take the ticket path: start a worktree with `kaizen ticket start <project> <issue> --spec <N>` for the issue whose code the fix touches (an integrated ticket can be started again),
hand it to a fresh implementer, and integrate it as above.
A fix that touches several tickets' code goes on one of their issues with `--slug review-fixes`, so its branch names it as review fixes rather than that ticket's work.

## Ship and finish (skill steps 8 and 9)

Write the PR body with the `pr` skill to a file outside the project, then:

```sh
kaizen spec ship <N> --title "<PR title>" --body-file <file>
```

It adds the `Closes` lines, so the body file leaves them out.
Hand the PR URL to the user.
To change the PR's body later, edit the body file and rerun `kaizen spec ship` with the same `--title`: it updates the open PR and keeps the `Closes` lines.
To wait for its CI, run `kaizen pr wait spec-<N>` from the project's root, as [implement.md](implement.md) describes for a ticket's PR.
`integrate` already removed every ticket worktree, so the skill's cleanup waits for the merge.
After the user says the PR merged:

```sh
kaizen spec finish <N>
```
