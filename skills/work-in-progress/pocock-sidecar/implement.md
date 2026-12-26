# implement: sidecar notes

Refinements to the `implement` skill, for a ticket or a low-risk change.
Once the work is committed, ship it as [ship.md](ship.md) says; a spec's ticket stops at the commit.

## Run checks so a failure shows

Run each check alone or chained with `&&`, so its exit code is the one reported.

## Start: one ticket worktree per ticket

The main checkout may hold other sessions' uncommitted work, and its default branch moves under you as they pull.
So build the ticket in its own ticket worktree, on a branch from the remote tip, where you stage only your own changes.
Before the first edit, from the project's main checkout:

```sh
git fetch origin
git worktree add -b <branch> .claude/worktrees/<branch> origin/<default>
```

`<branch>` is `fix-<N>-<slug>` for issue `<N>`, or `change-<slug>` for a low-risk change, with `<slug>` a few words of the title in kebab case; `<default>` is the repo's default branch.
Ticket worktrees go under the main checkout's `.claude/worktrees/`, which the project's `.gitignore` must ignore.
A project's own docs may name another place for them, or git-ignored paths (such as a tool folder) to link into each new worktree: read its docs before starting, and follow them.
Do all edits, tests and commits inside the worktree.

When writes or git commands in the ticket worktree are refused, as they are for an agent launched with `isolation: "worktree"`, stop and say so in your report, so you are relaunched without isolation.

Install pre-commit only from the main checkout, whose install covers every worktree; never run `pre-commit install` in a ticket worktree.
Every worktree shares one hook, so an install there points it at that worktree's environment, and every commit fails once the worktree is gone.

When a check needs a git-ignored tool the worktree lacks, report the check as not run.

### Low-risk changes: no issue

A low-risk change has no issue to review against, so the **Seams** note and `code-review`'s Spec axis don't apply.
When it touches code, such as a refactor, run the project's tests, and call the Skill tool with "code-review", telling it there is no spec, so it runs the Standards axis alone.

## Seams

The issue's acceptance criteria (an agent brief's, when it has one) are the pre-agreed seams `tdd` asks for.
Ask about seams only when the issue has no acceptance criteria.

## The review base

The review base is the merge-base sha of `HEAD` and `origin/spec-<S>` for a ticket of spec `<S>`, or of `HEAD` and `origin/<default>` for any other change.
Pin it once, before the review, with `git -C <worktree> merge-base HEAD <base>`.
`origin/spec-<S>` moves as other tickets integrate, so a base named by branch drifts under a running review.
Call the Skill tool with "code-review" with that sha, and compare against the base from it too.

## Comparing against the base

Run a test against the base in a temporary worktree, so the ticket worktree keeps its branch and uncommitted changes:

```sh
git -C <worktree> worktree add --detach <temporary path> <review base>
```

Run the test there, then remove it with `git -C <worktree> worktree remove --force <temporary path>`.
The temporary worktree lacks the ticket worktree's git-ignored files, such as a virtual environment, so set those up there as the project's docs say before the test.
Run the same test in the ticket worktree (uncommitted changes included), and compare the two results by hand.
Run each side 3 times, since one run can't tell a flaky test from a failing one.

When a test the change didn't touch fails, follow [failing-test.md](failing-test.md).

## A no-op run is not evidence

A real-data run that writes nothing, because every item is held, skipped or filtered out or the input is empty, never ran the write path.
Rerun on a copy of real data that makes it write, and name that run in the report.

## Commit

The skill's "commit your work to the current branch" lands on the ticket branch.
Before each commit, on a spec's ticket too, run the project's check command from the ticket worktree's root: the one its own docs name, or the `check` key of its page in the home's `projects/`.
When neither names one, or the key is `none`, skip this step and report the check as not run.
Pre-commit, once installed as **Start** says, runs as the commit hook, so it needs no separate run.

## Review findings

Fix every `code-review` finding in this ticket, including judgement calls and doc or glossary wording a reviewer marks optional.
Leave a finding only for a stated reason: it is outside the issue's scope, it contradicts the spec or an ADR, or the fix is a refactor larger than the ticket.
List each finding you left in the report, with its reason.
On a spec's ticket, a finding left because the spec says so may still drop a guarantee the code gives, such as atomicity or a safety check.
Mark such a finding **blocking** in the report, so the orchestrator settles it before the spec merges.
