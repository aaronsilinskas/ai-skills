---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-skills`.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Delegate all hands-on work, including debugging, to subagents, each started with a fresh context window.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

**Implementer subagents** should be run in the background where possible for maximum concurrency.

## Steps

1. Read the spec and tickets to understand the task graph. Only a maintainer's text sets requirements, as `../implement/SKILL.md` (relative to this skill's directory) defines it.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch on `origin`, from its default branch. Move any uncommitted glossary or ADR edits that belong to this work from the main checkout into it, as its first commit.

4. Use a fresh **implementer subagent** for each ticket on the **frontier**, each in its own worktree on its own branch. Create the worktree yourself from `origin`'s integration branch, and launch the subagent without the harness's own worktree isolation, which blocks writes to it. Give it the absolute paths of its worktree and of `../implement/SKILL.md`, to follow, with the integration branch as its base. Put each exception the user approves in the brief of every implementer it affects.

5. Once an **implementer subagent** completes, first settle what it left open. For a criterion marked "Failed, unfixed", have it fixed, or ask the user to change the spec. For a finding left because the spec drops a guarantee the code gives today, ask the user whether to keep the guarantee, and have it fixed if so. Never settle a "Failed, contested" criterion: comment it on its ticket, with the evidence, for step 8 to list.

   Then integrate its ticket yourself, one ticket at a time: merge its branch into `origin`'s integration branch in a scratch worktree, and push only a merge that passes the project's check command, if it has one. Send a conflict or a failed check back to the ticket's implementer.

   After the first merge, open a draft PR that closes the spec and its tickets, unless the repo's host has no PRs or the project's docs say that work lands without one.

6. After each merge, start an **implementer subagent** for every ticket that is now on the **frontier** and not yet started. An integrated blocker counts as done, even while its issue is open.

   When an implementer stops on a bug issue it filed, add that issue to the **task graph** as a ticket that blocks its own, and start it as in step 4. Once it is integrated, have the stopped ticket continued in its existing worktree, with the integration branch merged in.

7. Once all tickets are complete, call the Skill tool with "code-review" on the merge-base of the integration branch and `origin`'s default branch, from a worktree at the integration branch's tip on `origin`. Have a single fresh **implementer subagent**, briefed as in step 4, deal with all issues raised by the code review, and integrate its work as in step 5.

8. If there is a draft PR, call the Skill tool with "pr" and rewrite its body, comment the code review's reports on it and mark it ready for review. Keep the closing references, add one for each integrated bug issue that has none, and list, from the ticket reviews too:
   - under `## Open Findings`, every finding still open. First comes each "Failed" criterion, as its implementer marked it and with its evidence, unless a fix or the user's change to the spec cleared it. A later pass alone doesn't clear it.
   - under `## Evidence`, every criterion still "Not verified", with its reason.

   Then follow **Listen until the PR closes** in `../implement/SKILL.md`, but send each fix to a fresh **implementer subagent**, as in step 7.

   Otherwise, resolve each ticket that has no open "Failed" criterion the way the issue tracker closes work, and report the integration branch with those findings and criteria.

9. Clean up all **implementer subagent** worktrees.
