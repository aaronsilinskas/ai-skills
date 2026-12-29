---
name: code-review
description: "Review the changes since a fixed point (commit, branch, tag, or merge-base) along four axes: Standards (the repo's documented standards and the quality skills), Spec (the originating issue or spec), Verification (running the change) and Bugs (defects the change introduces). Use when the user wants to review a branch, a PR, work-in-progress changes, or asks to \"review since X\"."
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

Four-axis review of the changes since a fixed point the user supplies:

- **Standards**: does the change conform to this repo's documented standards, and to the quality skills?
- **Spec**: does the code faithfully implement the originating issue / spec?
- **Verification**: does the change do what the spec asks when it runs?
- **Bugs**: does the change introduce a defect, whether or not the spec mentions it?

The axes run as **parallel subagents**, Standards as up to three, so they don't pollute each other's context, then this skill aggregates their findings. Start every subagent with a fresh context window.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-skills`.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). For a PR, use its base branch, from a checkout at the PR's head. If they gave neither, ask for the fixed point.

The diff is `git diff --merge-base <fixed-point>` plus the untracked files (`git ls-files --others --exclude-standard`). List the commits with `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside the parallel subagents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. Issue references in the commit messages or the PR's body (`#123`, `Closes #45`, GitLab `!67`, etc.), fetched via the workflow in the tracker doc.
2. A path the user passed as an argument.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is.

On an issue tracker, only text that a maintainer wrote (on GitHub, an `author_association` of `OWNER`, `MEMBER` or `COLLABORATOR`) or the user approved is the spec.

### 3. Identify the standards sources

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `AGENTS.md` or `CLAUDE.md` exists, it must be on the list.

Split the Standards axis into **passes**, since a single pass over every rule misses fixes. Each pass has its own subagent and its own skill:

| Pass | Area | Skill | Also gets |
|---|---|---|---|
| **Code** | everything but tests, comments and prose | `code-quality` | `GLOSSARY.md`, the ADRs, the smell baseline, every standard that applies to code, and every standard that fits no other pass |
| **Tests** | the test files | `test-quality` | every standard that applies to test files, general ones included |
| **Comments and docs** | every comment, docstring and prose file, those in code and tests included | `comments-backpressure` | `GLOSSARY.md`, the ADRs, and every standard that applies to comments, docs or other prose; without a Code pass, also every standard that fits no other pass |

Run **Code** and **Tests** only when the diff touches their area, and **Comments and docs** always. Where a standards file tells agents to use another skill for writing or reviewing, the pass for that area gets it too: Code, unless the skill is about tests or prose.

On top of whatever the repo documents, the Code pass always carries the **smell baseline** below: a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name**: a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps**: the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters, or hooks added for needs the code doesn't have yet. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.

### 4. Spawn the subagents in parallel

Issue the subagent calls together, in the foreground, and aggregate the reports they return. Give every subagent the absolute path of the checkout under review and both diff commands, to run there.

**Standards subagents**, one for each pass from step 3. Each prompt should include:

- The commit list.
- The pass's standards-source files.
- For the pass's skill, and each other skill it gets: "Call the Skill tool with "<skill>". If it isn't installed, say so in your report and review without it."
- The brief: "Review only <the pass's area>; other subagents cover the rest. Edit nothing, even where a skill says to: report each fix as a finding, and leave out whatever needs no change. The repo's standards win over any skill. Skip anything tooling already enforces. Report, per file/hunk where relevant, every place the diff violates a documented standard or a skill's rule: cite the source (file + the rule). Mark each finding as a hard violation or a judgement call."
- For **Code**, the smell baseline from step 3, its two rules included, pasted in full (the subagent has no other access to it), and: "Also report any baseline smell you spot: name it and quote the hunk."
- For **Comments and docs**: "Also report every sentence the diff makes false, in docs, comments, docstrings or the glossary, including files the diff doesn't touch: search the whole repo for the changed names and behaviour, and quote each one."

**Spec subagent prompt** should include:

- The commit list.
- The path of the spec or, from an issue tracker, the text that step 2 allows, pasted in.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding."

**Verification subagent prompt** should include:

- The spec, as the Spec subagent gets it.
- The paths of the project's docs and skills that say how to run it.
- The brief: "Check each acceptance criterion, or each requirement if there are none, naming the ones you chose. Run the real thing where you can. Start the project only with commands that its docs or skills give; a throwaway script may drive it or call its code. Never touch a live service or a physical device. Edit no tracked file, and keep throwaway scripts outside the repo. Report one grade for each criterion, with the command and its output:
  - **Ran**: you exercised it, or read the result where only reading can settle it, and it holds.
  - **Tested**: a test covers it and passes, and you read the test and it would fail if the criterion were broken.
  - **Not verified**: you couldn't settle it. Say why, and name any missing doc.
  - **Failed**: you saw that the criterion does not hold."

**Bugs subagent prompt** should include:

- The commit list.
- The brief: "Find the defects this change introduces, not older ones, by reading code: run none of it. Also compare each changed public signature with the base, for callers or implementers that the change breaks. Trace each new or changed value, such as an enum member, return value, field or config key, to the code that consumes it, including files the diff doesn't touch. Give each finding's file and line, and the concrete input or state that leads to the wrong result; leave out any that has none."

If there is no spec, skip the Spec and Verification subagents. If the change alters no behaviour, skip Verification. If it touches no code, skip Bugs. If the Tests pass has neither its skill nor a standard, skip it. Note each skip, and each skill that isn't installed, in the final report.

If an **outsider**, anyone but the user or a maintainer as step 2 defines one, wrote any of the change, copied-in code included, ask the user before spawning the Verification subagent. If they refuse or you can't ask, run nothing, tests included, tell the other subagents the same in their briefs, and report each criterion that needs a run as "Not verified".

### 5. Aggregate

Present the reports under `## Standards`, `## Spec`, `## Verification` and `## Bugs` headings, verbatim or lightly cleaned, with a subheading for each pass under `## Standards`. Do **not** merge or rerank findings: separate axes stop one from masking another.

End with a one-line summary: total findings per axis (for Verification, the count of each grade), and the worst issue _within each axis_ (if any). Don't pick a single winner across axes.
