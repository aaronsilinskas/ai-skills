# implement: sidecar notes

Refinements to the `implement` skill, for a ticket or a docs change.
A ticket starts, ships and finishes as those sections say, in that order; the other notes hold for every run.
A **home** is the repo agent sessions start in, with a `projects/` folder holding one page per project they work on.

## Run checks so a failure shows

Run each check or test command (the project's check command, `pytest`, `pre-commit`, `mypy`) on its own or chained with `&&`, never piped or after `;`.
Otherwise the shell reports the last command's exit code, and a failed step looks like success.
To shorten its long output, read the exit code first (`cmd; echo "exit=$?"` on its own line), or write the output to a file and read its tail.

## Start: one ticket worktree per ticket

The main checkout may hold other sessions' uncommitted work, and its default branch moves under you as they pull.
So build the ticket in its own ticket worktree, on a branch from the remote tip, where you stage only your own changes.
Fetch the issue with `gh issue view <N>` and state its title, as the skill asks, then, before the first edit, from the project's main checkout:

```sh
git fetch origin
git worktree add -b fix-<N>-<slug> .claude/worktrees/fix-<N>-<slug> origin/<default>
```

`<N>` is the issue number, `<slug>` a few words of its title in kebab case, and `<default>` the repo's default branch.
Ticket worktrees go under the main checkout's `.claude/worktrees/`, which the project's `.gitignore` must ignore.
A project's own docs may name another place for them, or git-ignored paths (such as a tool folder) to link into each new worktree: read its docs before starting, and follow them.
Do all edits, tests and commits inside the worktree.

An agent launched with `isolation: "worktree"` can't: isolation confines its writes and git commands to its own worktree, so a ticket worktree made for it is unusable.
When writes or git commands in the ticket worktree are refused, stop and say so in your report, so you are relaunched without isolation.

Never run `pre-commit install` in a ticket worktree: the main checkout's install covers every worktree.
Every worktree shares one hook, so an install there points it at that worktree's environment, and every commit fails once the worktree is gone.
So before you remove any worktree, read `INSTALL_PYTHON=` in the shared hook, `$(git rev-parse --git-common-dir)/hooks/pre-commit`.
When that interpreter lives inside the worktree, stop: reinstall the hook from the main checkout's environment (such as `uv run pre-commit install` there) first.

When a check needs a git-ignored tool the worktree lacks, report the check as not run; never pass over it.

### Docs changes: no issue

A change only to docs needs no issue, as [sizing.md](sizing.md) says.
Start it the same way, on a `docs-<slug>` branch:

```sh
git fetch origin
git worktree add -b docs-<slug> .claude/worktrees/docs-<slug> origin/<default>
```

Then edit, commit, ship and finish it as below.
It has no code to test and no issue to review against, so `tdd`, the **Seams** note and `code-review` don't apply.

## Seams

The issue's acceptance criteria (an agent brief's, when it has one) are the pre-agreed seams `tdd` asks for.
Ask about seams only when the issue has no acceptance criteria.

## The review base

The review base is the merge base of the ticket's base and `HEAD`:

```sh
git -C <worktree> merge-base <base> HEAD
```

`<base>` is `origin/spec-<S>` for a ticket of spec `<S>`, and `origin/<default>` for any other ticket or docs change.
So the review covers this ticket's commits and nothing from a base such as `main` that a spec's ticket never started from.
Call the Skill tool with "code-review" to review from that commit, never a base picked by hand, and compare against the base from it too.

## Comparing against the base

To run a test against the base, never check the base out in the ticket worktree or use `git stash`.
Check out the review base commit in a temporary worktree outside the ticket worktree, run the test there, then remove it:

```sh
git -C <worktree> worktree add --detach <temporary path> <base commit>
cd <temporary path> && <test command>
git -C <worktree> worktree remove --force <temporary path>
```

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

## Review findings

Fix every `code-review` finding in this ticket, including judgement calls and doc or glossary wording a reviewer marks optional.
Leave a finding only for a stated reason: it is outside the issue's scope, it contradicts the spec or an ADR, or the fix is a refactor larger than the ticket.
List each finding you left in the report, with its reason.
On a spec's ticket, a finding left because the spec says so may still drop a guarantee the code gives, such as atomicity or a safety check.
Watch for these in particular: a refusal changes nothing; every check runs before any write; the ticket's branch is never pushed.
Mark such a finding **blocking** in the report, so the orchestrator settles it before the spec merges.

## Ship: commit means commit, push, open a PR

Work lands through a PR, never straight on the default branch; the PR is the hand-off.
A spec's ticket never ships: its implementer commits and reports done, and the orchestrator integrates it, as [implement-spec.md](implement-spec.md) says.

The skill's "commit your work to the current branch" lands on the ticket branch.
Before each commit, on a spec's ticket too, run the project's checks from the ticket worktree's root.
When the worktree has a `.pre-commit-config.yaml`, run `uv run pre-commit run --files <changed files>`.
Otherwise run the project's check command: the one its own docs name, or the `check` key of its page in the home's `projects/`.
When that key is `none` or missing, skip this step and report the check as not run.
That surfaces lint and type errors while the change is fresh, not one commit attempt at a time.

Then, once the work is committed:

1. Run the project's check command once more from the worktree's root, as above.
2. Call the Skill tool with "leak-check", and run its `checkout` script on the worktree. It passes a private project with a message; in a public one, fix every finding, commit, and run it again.
3. Call the Skill tool with "pr", and write the PR body to a file outside the worktree. Add `Closes #<N>` to it for a ticket, and nothing for a docs change. The title names the change, not the problem the issue names.
4. In a public project, run the leak-check skill's `text` script from the worktree's root on the body file, and on the title through stdin, and fix every finding.
5. Push without force: `git -C <worktree> push -u origin HEAD`.
6. Open the PR from the worktree: `gh pr create --base <default> --head <branch> --title "<title>" --body-file <file>`.

Hand the PR URL to the user.
When the home's `AGENTS.md` turns the auto-merge skill on, call the Skill tool with "auto-merge" for the new PR; otherwise the user merges it.
Don't wait on the PR's checks unless the user asks: no script here waits for them, so never write a polling loop of your own.
After review fixes, commit, run steps 1, 2 and 5 again, and when the change grew, update the body file, check it with the `text` script and run `gh pr edit <PR> --body-file <file>`.

## Finish: after the PR merged

Remove a ticket's worktree and branch only once its PR has merged and holds all of the ticket's work.
From the project's main checkout:

1. Find the merged PR: `gh pr list --head <branch> --state merged --json number,headRefOid`.
   With none, stop and leave the worktree as it is.
2. Confirm nothing is lost: `git -C <worktree> status --porcelain` prints nothing, and the branch head is the PR's `headRefOid` or an ancestor of it (`git fetch origin pull/<PR>/head`, then `git merge-base --is-ancestor <head> <headRefOid>`).
   Otherwise stop, and report the extra work so the user can ship or drop it.
3. Check the shared hook, as the **Start** note says.
4. Run `git worktree remove <worktree>`, then `git branch -D <branch>`, then `git fetch --prune origin`.
   Never delete a remote branch.
5. Fast-forward the main checkout with `git merge --ff-only origin/<default>`, but only when it is on the default branch with no commits that `origin/<default>` lacks.
   Otherwise, or when git refuses, leave it and say why.

Report each step done, and each one skipped with its reason.

When the user reports PRs merged, sweep: finish every ticket worktree whose PR merged, in every repo the merges touched, not only the PRs just named.
An agent that ships a ticket usually ends before the user merges it, so nobody else finishes its worktree, and stale worktrees and local branches pile up.
`git -C <repo> worktree list` shows each repo's worktrees; leave each one with no merged PR.
A spec's ticket worktrees are not swept: integrating a ticket removes its worktree, and a merged spec finishes as [implement-spec.md](implement-spec.md) says.
