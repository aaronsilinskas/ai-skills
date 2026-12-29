---
name: feature-backpressure
description: "Push back on feature creep: weigh a user-facing feature (command, flag, option, config key, endpoint, screen) against evidence it is used, and build the smallest version. Use when a request or spec adds new surface, when deciding whether a feature is worth building, or when asked which features to cut, trim or deprecate. Not for internal refactors, module design, reviewing a diff, bug fixes, or comments and docstrings, which add no surface."
argument-hint: "feature proposal to weigh, or a project, module or path to audit"
---

# Feature Backpressure

An agent writes a feature cheaply, and the project pays for it on every later change: code to keep working, tests, docs, help text, one more thing for a user to learn. Feature creep is that cost piling up, one small addition at a time. Backpressure weighs each feature before it lands, so the project grows by the features its users reach for.

A **feature** is one unit of the surface users interact with: a command, option, config key, enum value, GUI screen or control, service endpoint or environment variable. How the code does the work is not a feature: it counts as cost of the feature that runs it. Each feature but the top-level ones sits under a **parent**, the feature whose behaviour it changes, so one option can be dropped while its command stays.

To audit existing features, read [AUDIT.md](AUDIT.md) and follow it in place of **Proposal Mode**.

## Cost, Use and Value

Three inputs settle a feature, and each has one owner:

- **Cost**, measured by you, as two figures side by side:
  - **lines**: the code, tests, docs and help text it adds.
  - **spread**: the files it touches, the classes and functions, the interfaces it exposes or changes, and the seams it crosses. A **module** is a unit of code with an interface and an implementation behind it; its **interface** is everything a caller must know to use it; a **seam** is a place where behaviour can change without editing in that place, such as a plugin point or an adapter boundary.

  Spread weighs heaviest, since every later change pays for each file, interface and seam a feature reaches. Keep the two figures apart: one score would hide a short feature that crosses three seams. Then name in a few words what they miss, such as new failure modes or interactions with other features.
- **Use**, measured by you, from evidence (below). "Might be useful" is a guess, and a guess counts as unknown use.
- **Value** to the people using it, rated by the user: **high**, **low** or **unsure**. Ask only where cost and use leave a part undecided, and record the answer in the ledger. The user knows their users, so leave the rating as `-` until they give it.

## Evidence of Use

Name the source for every use claim:

- **The request.** A user asking for a feature is evidence of their use of it. It covers what they named and no more: extras a spec adds, extras you would add, and options beyond the ones they named need evidence of their own.
- **The user's knowledge**: asked once per undecided part, then read from the ledger.
- **The project's own issue tracker**: requests and reports that name the feature or the need behind it. Another project's issues show that project's needs, not this one's.
- **Agent transcripts**, for a tool agents run: the calls of a command or flag.
- **Reachability**: whether a user can get to the feature at all (a menu, a route, a documented command).
- **Telemetry**, where the project has it.

When none of them settles the use, the use is unknown: say so, and name the evidence that would settle it.

## Proposal Mode

Run it before building a feature that a spec proposes or a request asks for. When the request points at a spec, issue or design document you can't find, ask for it before building anything, since a guess at a missing spec wastes the whole build. A feature you add on the way while implementing something else is not weighed here: name it in your handback with its cost and use, so the user can weigh it there.

1. Read the ledger. A feature, or a near match, with a **decline** or **deferred** row stays at that verdict until the row's revisit condition comes up: cite the row and stop.
2. Split the proposal into its parts, one per command, option, config key or enum value, each under its parent, and name each part's cost.
3. Give each part's evidence of use, with its source. Then state the proposal's premise, in one sentence each, with a pair for each need when it serves several:
   - **For**: who the feature is for and what they lose without it. When the request and the evidence don't say, it is your reading: mark that part `Inferred:`.
   - **Assumes**: the need that must be real and typical, or every version of the feature is pointless, the smallest included; and what the evidence says about that need. One session or one request is thin evidence: say so, but it is no reason to refuse or delay what the user asked for.
4. Find the smallest version that serves the evidenced use.
5. Ask the user to rate the value of each undecided part.
6. End on one verdict, since the user acts on one:
   - **build**: the evidenced use covers the whole proposal.
   - **build smaller**: build the smallest version, and list each deferred extra with what would bring it back.
   - **measure**: nothing in the proposal has evidenced use; name the evidence that would settle it and how to gather it.
   - **decline**: the cost outweighs the evidenced use and the user's value rating.

   What the user asked for already has its use, so only its size is in question: build it, or build smaller when the full version costs more than the ask needs. The smallest version of an ask always gets built. Measure and decline are for parts nobody asked for.
7. Write the ledger rows the verdict makes.

Report it as a **Cost and use** section:

```markdown
## Cost and use

| Part | Lines | Spread | Use (source) |
| --- | --- | --- | --- |
| `export` command, JSON output | ~90: the command, its tests, a README section | 3 files, 2 functions, 1 new command, no new seam | 4 issues ask to move data out (#12, #31, #40, #52) |
| `--format csv` | ~60: a second writer and its tests | 2 files, 1 class, 1 new flag, a writer seam with two adapters | none: every request names JSON |

For: people who keep their data in the tool; without `export` they retype it to use it anywhere else (#12, #40).
Assumes: users need their data elsewhere more than once, or `export` is pointless; four people asked, and two of them do it every month (#31, #52).
Smallest version: `export` with JSON output only.
Verdict: **build smaller**. Deferred: `--format csv`, revisit when an issue asks for CSV.
```

## Feature Ledger

Each project keeps its decisions in `docs/feature-backpressure.md`, one Markdown table at that fixed path, so the user answers each unknown once. Create it with its first row:

```markdown
# Feature backpressure ledger

| Feature | Verdict | Value | Reason | Date | Revisit when |
| --- | --- | --- | --- | --- | --- |
| `export --format csv` | deferred | unsure | every request names JSON | 2026-11-26 | an issue asks for CSV |
| `sync --watch` | decline | low | one request, and cron covers it | 2026-11-26 | a second user asks |
| usage counter on `report` | measure | - | no evidence of use yet | 2026-11-26 | 30 days of the counter |
| `plugin` config key | build | - | groundwork for plugins | 2026-11-26 | the plugins spec starts |
| `init` command | keep | user | core setup path | 2026-12-01 | - |
```

One row per decided feature. **Verdict** holds a proposal or audit verdict, or **deferred** for an extra a build-smaller verdict left out. **Value** holds the user's rating, `user` when the user gave the verdict itself in an audit, or `-` when they weren't asked. **Revisit when** names what reopens the row: the signal a measure row waits for, the request a deferred or declined one waits for, or the work that groundwork was built for.

- The change that acts on a verdict (a cut, a shrink, a merge, a deferred extra built) updates its row in the same commit, so the ledger describes the code as it is.
- Only a hard-to-reverse decision with a real trade-off also gets an architecture decision record (ADR), in the project's ADR folder (`docs/adr/` when it has none): the context, the decision and its consequences, in a few lines. Point the row's reason at it.

## Checklist

- [ ] The ledger was read first, and no declined or deferred item came back before its revisit condition
- [ ] Every part has its lines and spread side by side, and its use with the use's source
- [ ] The report says who the feature is for, what they lose without it, and the need it assumes, with your own reading marked `Inferred:` and thin evidence named as thin
- [ ] What the user asked for was weighed by size alone; measure and decline went only to parts nobody asked for
- [ ] Value came from the user, asked only where cost and use left a part undecided
- [ ] The report ends on one verdict, with deferred extras or the settling evidence named, and the ledger holds its rows
