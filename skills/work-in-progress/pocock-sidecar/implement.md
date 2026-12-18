# implement: sidecar notes

Refinements to the `implement` skill, for a ticket or a docs change.
Once the work is committed, ship it as [ship.md](ship.md) says; a spec's ticket stops at the commit.

## Run checks so a failure shows

Run each check or test command (the project's check command, `pytest`, `pre-commit`, `mypy`) on its own or chained with `&&`, never piped or after `;`.
Otherwise the shell reports the last command's exit code, and a failed step looks like success.

## Start: one ticket worktree per ticket

The main checkout may hold other sessions' uncommitted work, and its default branch moves under you as they pull.
So build the ticket in its own ticket worktree, on a branch from the remote tip, where you stage only your own changes.
Fetch the issue with `gh issue view <N>` and state its title, as the skill asks, then, before the first edit, from the project's main checkout:

```sh
git fetch origin
git worktree add -b <branch> .claude/worktrees/<branch> origin/<default>
```

`<branch>` is `fix-<N>-<slug>` for issue `<N>`, or `docs-<slug>` for a docs change, with `<slug>` a few words of the title in kebab case; `<default>` is the repo's default branch.
Ticket worktrees go under the main checkout's `.claude/worktrees/`, which the project's `.gitignore` must ignore.
A project's own docs may name another place for them, or git-ignored paths (such as a tool folder) to link into each new worktree: read its docs before starting, and follow them.
Do all edits, tests and commits inside the worktree.

An agent launched with `isolation: "worktree"` can't: isolation confines its writes and git commands to its own worktree, so a ticket worktree made for it is unusable.
When writes or git commands in the ticket worktree are refused, stop and say so in your report, so you are relaunched without isolation.

Install pre-commit only from the main checkout, whose install covers every worktree; never run `pre-commit install` in a ticket worktree.
Every worktree shares one hook, so an install there points it at that worktree's environment, and every commit fails once the worktree is gone.

When a check needs a git-ignored tool the worktree lacks, report the check as not run.

### Docs changes: no issue

A change only to docs needs no issue, as [sizing.md](sizing.md) says.
It has no code to test and no issue to review against, so `tdd`, the **Seams** note and `code-review` don't apply.

## Seams

The issue's acceptance criteria (an agent brief's, when it has one) are the pre-agreed seams `tdd` asks for.
Ask about seams only when the issue has no acceptance criteria.

## The review base

The review base is `git -C <worktree> merge-base <base> HEAD`, where `<base>` is `origin/spec-<S>` for a ticket of spec `<S>`, and `origin/<default>` for any other ticket or docs change.
So the review covers this ticket's commits and nothing from a base such as `main` that a spec's ticket never started from.
Call the Skill tool with "code-review" to review from that commit, never a base picked by hand, and compare against the base from it too.

## Comparing against the base

Run a test against the base in a temporary worktree, so the ticket worktree keeps its branch and uncommitted changes:

```sh
git -C <worktree> worktree add --detach <temporary path> <review base>
```

Run the test there, then remove it with `git -C <worktree> worktree remove --force <temporary path>`.
The temporary worktree lacks the ticket worktree's git-ignored files, such as a virtual environment, so set those up there as the project's docs say before the test.
Run the same test in the ticket worktree (uncommitted changes included), and compare the two results by hand.
Run each side 3 times, since one run can't tell a flaky test from a failing one.

## A failing test outside the change

When a test the change didn't touch fails, settle its verdict before reporting: run the test alone, then its file, each on the ticket and on its base as above.
Report one verdict, quoting each command and its results on each side as evidence.

- **caused**: it fails every run on the ticket and passes every run on the base. Fix it in this ticket.
- **pre-existing**: it fails every run on both. Name the test in the report, so it can be filed as its own issue.
- **flaky**: any other mix of results, or the test alone and its file disagree. Name the test in the report too.

## A no-op run is not evidence

A real-data run is a **no-op** when it writes nothing: every item is held, skipped or filtered out, or the input is empty.
It shows only that the code chose to do nothing; the write path never ran, and limits that only real data reaches, such as a line length or a file size, stay untested by fixtures.
When the ticket's real-data run is a no-op, copy the real data to a scratch location and run the change there on input that makes it write, so every write the feature makes runs at least once on real data.
In the report, name the run that exercised the write path: its command, the data it ran on and what it wrote.

## Commit

The skill's "commit your work to the current branch" lands on the ticket branch.
Before each commit, on a spec's ticket too, run the project's checks from the ticket worktree's root.
When the worktree has a `.pre-commit-config.yaml`, run `uv run pre-commit run --files <changed files>`.
Otherwise run the project's check command: the one its own docs name, or the `check` key of its page in the home's `projects/`.
When that key is `none` or missing, skip this step and report the check as not run.

## Review findings

Fix every `code-review` finding in this ticket, including judgement calls and doc or glossary wording a reviewer marks optional.
Leave a finding only for a stated reason: it is outside the issue's scope, it contradicts the spec or an ADR, or the fix is a refactor larger than the ticket.
List each finding you left in the report, with its reason.
On a spec's ticket, a finding left because the spec says so may still drop a guarantee the code gives, such as atomicity or a safety check.
Watch for these in particular: a refusal changes nothing; every check runs before any write; the ticket's branch is never pushed.
Mark such a finding **blocking** in the report, so the orchestrator settles it before the spec merges.
