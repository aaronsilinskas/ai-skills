---
name: feature-backpressure
description: "Push back on features: weigh each one's cost against evidence of its use, propose the smallest version that serves it, and audit existing ones into cut, merge, shrink, measure or keep. Use when about to add a feature, flag, option or config key, when a spec or request proposes one, or when asked to audit a project's features."
argument-hint: "feature proposal to weigh, or a project, module or path to audit"
---

# Feature Backpressure

A **feature** is one unit of the surface users interact with, whatever the interface. The units are commands (hooks included), options, config keys, enum values, GUI screens and controls, service endpoints and environment variables. Internal design and behaviour, how the code does the work, is not a feature: it counts only as cost of the feature that runs it, and optimizing it belongs to the improve-codebase-architecture skill.

Each feature but the top-level ones sits under a **parent**, the feature whose behaviour it changes, and always gets its own row and verdict there, unless its parent's ledger row settles it (see **Feature Ledger**):

- A command's or screen's **options** are its flags and settings. A second spelling of one (`-v` for `--verbose`, the `--no-` form of a boolean flag) is an option of its own.
- A **mode** a command enters when an argument is passed or omitted (a ticket-start command run without an issue number starts a docs change instead) is a feature under its command, like an option, so it can be cut while the command stays.
- A **config key** read by one feature goes under that feature, as one of its options. A key read by many goes under the config file that holds it, itself a parent.
- An option or config key that takes one of a fixed set of values (an export format of csv, xls or txt) has each value as an **enum value** under it, a feature of its own, so one value can be cut while the option stays.
- Other positional arguments and output format are part of their command: their cost and use count toward the command, with no row of their own.

An agent writes a feature cheaply, and the project pays for it on every later change: code to keep working, tests, docs, help text, one more thing for a user to learn. Feature creep is that cost piling up, one small addition at a time. Backpressure weighs each feature before it lands, so the project grows by the features its users reach for.

Three inputs settle a feature, and each has one owner:

- **Cost**, measured by you, as two figures side by side, never folded into one score:
  - **lines**: the code, tests, docs and help text it adds.
  - **spread**: how far it reaches. Count the files it touches, the classes and functions, the interfaces it exposes or changes (commands, flags, config keys) and the seams it crosses, with **module**, **interface** and **seam** as the codebase-design skill defines them.

  Then name in a few words what the figures miss: new failure modes, interactions with other features. Spread weighs heaviest, since every later change pays for each file, interface and seam a feature reaches. To rank features by cost, compare seams crossed, then interfaces, then files, then classes and functions, and break a tie on lines.
- **Use**, measured by you, from evidence (below). "Might be useful" is a guess, and a guess counts as unknown use.
- **Value** to the people using it, rated by the user: **high**, **low** or **unsure**. Ask only for a feature that cost and use leave undecided (its use is unknown, or real use meets a real cost and neither clearly wins), and record the answer in the ledger. The rating is the user's alone: leave it as `-` until they give it.

## Evidence of Use

Name the source for every use claim:

- **The user's knowledge**: asked once per undecided feature, then read from the ledger.
- **The issue tracker** of the project being weighed, and only its own: requests and reports that name the feature or the need behind it. Another repo's issues, a predecessor's or a home's included, are not evidence of this project's use.
- **Agent transcripts**, for a tool agents run: the calls of a command or flag.
- **Reachability**: whether a user can get to the feature at all (a menu, a route, a documented command).
- **Telemetry**, where the project has it.

When none of them settles the use, the use is unknown: say so, and name the evidence that would settle it.

## Proposal Mode

Run it before building a feature that a spec proposes or a request asks for.

1. Read the ledger. A feature, or a near match, with a **decline** or **deferred** row stays at that verdict unless the row's revisit condition has come up: cite the row and stop.
2. Split the proposal into its parts, one per feature as defined above, each under its parent, and name each part's cost.
3. Give each part's evidence of use, with its source.
4. Find the smallest version that serves the evidenced use.
5. Ask the user to rate the value of each undecided part (see **Value** above).
6. End on exactly one verdict:
   - **build**: the evidenced use covers the whole proposal.
   - **build smaller**: build the smallest version, and list each deferred extra with what would bring it back, for the user to add back.
   - **measure first**: the use is unknown; name the evidence that would settle it and how to gather it.
   - **decline**: the cost outweighs the evidenced use and the user's value rating.
7. Write the ledger rows the verdict makes (see **Feature Ledger**).

Report it as a **Cost and use** section:

```markdown
## Cost and use

| Part | Lines | Spread | Use (source) |
| --- | --- | --- | --- |
| `export` command, JSON output | ~90: the command, its tests, a README section | 3 files, 2 functions, 1 new command, no new seam | 4 issues ask to move data out (#12, #31, #40, #52) |
| `--format csv` | ~60: a second writer and its tests | 2 files, 1 class, 1 new flag, a writer seam with two adapters | none: every request names JSON |

Smallest version: `export` with JSON output only.
Verdict: **build smaller**. Deferred: `--format csv`, revisit when an issue asks for CSV.
```

A feature you add while implementing something else, one the issue didn't ask for, you may build: name it in your handback with its cost and use, so the user can weigh it there.

## Audit Mode

Run it when the user asks to audit a project's features, or one module or path of them. An audit only reports: it gives each feature one verdict with its evidence, the user approves each cut, and each cut ships as its own change.

1. **Read the ledger**, and apply its audit rules (see **Feature Ledger**) before scanning.
2. **Scan the scope.** List every feature in it that a user reaches, by the units and parents defined at the top, each child under its parent, so an unused flag or mode of a used command, or an unused value of a used option, is a cut of its own. Date each feature by the commit that added it (for a flag, the commit that added its argument definition), following its history across moves and imports back to where it first appeared.
   Give each feature a **use case**: one or two sentences on who uses it and for what, read from its help text, docs, tests and code, so the user knows what it is without opening its docs or the app. When those sources don't state its purpose, the use case is your reading: start it with `Inferred:`.
3. **Measure cost and use** for each, by the evidence sources above and **Counting use** below. Internal code adds to the cost of the feature that runs it, never a row of its own.
4. **Decide each feature's verdict, once**: the first that fits, trying them in this order.
   1. **trivial**: it adds no surface of its own beyond another name for an existing feature (an alias such as `kz` for `kaizen`, a second spelling of a flag, the `--no-` form that only turns off an on-by-default flag), and has no branches, docs or tests of its own. Count it and move on. Every other feature is weighed, however small: a `--no-` flag that skips a check or safeguard has logic of its own.
   2. **cut**: it has a real cost and no evidenced use across its chances.
   3. **merge**: another feature does the same job, in the project or in a standard, maintained tool outside it (a project's own no-commit-to-branch hook duplicates the one in pre-commit-hooks); fold it into that one, and name the tool to switch to.
   4. **shrink**: it is used, but only some of its parts are, such as a positional argument or output format of a command that nobody uses; the unused parts go. An unused option, mode or enum value is a cut of its own, not a shrink of its parent.
   5. **measure**: its use is unknown, or it has real use and is in the costliest quarter of the features in scope, ranked by cost as **Cost** says (the top quarter, rounded up). Name the signal it waits for and where that would come from: for a used feature, the user's value rating. Telemetry may be that signal, named as a proposal of its own for proposal mode.
   6. **keep**: it has real use and sits outside the costliest quarter.

   When the feature is an error path or an escape hatch (a `--force`, a skip flag) that works around something the app could resolve itself, give the design change alongside the verdict: fix the cause, and drop the escape hatch.

   This verdict is the recommendation: the card's title, the approve-only list, the answer round and the saved list all carry it, and nothing later in the audit revises it. Judge a young feature, or one rare by design, like any other: by its use across its chances. When a parent's verdict is cut or merge, each of its children follows it and takes that verdict, since the parent's cut or merge takes them along; under any other parent verdict, each child keeps the verdict it earns on its own.
5. **Grade confidence** in each candidate's verdict by the criteria below, and list which held: **high** when every criterion holds, **medium** when some do, **low** when the evidence is too thin to test most of them. A high-confidence cut is a clear cut: the report lists it for approval only, a yes with no value rating. Every other candidate gets a card.
   - **cut**: zero use across its chances; no caller in code, docs, scripts or CI, where an error, refusal or help message that tells users to use it (`rerun with --force`) is a caller; no ledger row naming it groundwork.
   - **merge**: the other feature does the whole job; it is the project's own or a standard, maintained tool; no caller depends on a difference between the two.
   - **shrink**: the parts that go have zero use across their chances and no caller; the parts that stay have evidenced use.
   - **measure**: every evidence source was checked; the named signal can be gathered.
6. **Write the report and save the list**, as [HTML-REPORT.md](HTML-REPORT.md) specifies: the full feature list goes beside the report, so runs can be compared and the next audit diffs against this one. Diff against the last audit's list when one is at hand. Open the report, and ask the user to reply to its answer round.
7. **Take the answers.** The user replies in shorthand, naming each item by its number, then a verdict word with an optional reason: `1 keep: core setup path  2 keep  3b cut`. For an approve-only cut, `yes` means cut and `no` opens it for grilling (step 8). Write each answer to the ledger as it comes: the verdict, Value `user`, today's date, and the user's reason, or the card's when they gave none. A measure answer takes the card's signal as its revisit condition. An item the reply leaves out stays open, with no row.
8. **Grill** through any item the user questions or asks to talk through, and each approve-only cut answered `no`: call the Skill tool with "grilling", ask the user to rate its value, and write the decision to the ledger as it is made.
   A `no` overrides a high-confidence verdict, so grill for what the evidence missed (a caller the audit couldn't see, planned work, a reason for the feature), and start the row's reason with `overrides high-confidence cut:` and that finding. In your closing summary to the user, name the cut criterion that failed and suggest how the confidence rules could change to catch it: overrides are how this skill learns.

The audit is done when every feature in scope has its use case and one verdict with its cost and use, every candidate has its confidence and the criteria that held, the report and the full list are saved, each answer and each decision from the grilling is in the ledger, and each override's failed criterion is named in the closing summary.

### Counting use

Count what shows a feature serving someone, not what touches it:

- **A chance is each time the feature's trigger happened**: each run of its parent, for an option, mode or enum value; each spec or ticket, for a command run once per spec or ticket; each home or project, for a setup command or a config key; each session that worked in the project, for any other feature. Every use count, verdict and confidence criterion counts chances this one way. A feature whose trigger is rare by design, such as a setup command, then reads by its use per chance and its outcomes (homes made, repos registered), so a low count by design doesn't read as disuse; its card says it is rare by design.
- **Classify each call by what it did, not by who made it.** A call that uses a finished feature to get a job done is **use**, whoever made it: a reviewer running `ticket diff` to review a branch is a user of `ticket diff`. A call that exercises the feature under construction is **build**, and is dropped: a run that tries, tests or verifies an edit to that feature's own code, whether the session that made the edit or a sub-agent checking it ran it. Find those edits by every route (the Edit or Write tools, a Bash write such as `sed -i`, a redirect or `git apply`), not from Edit calls alone.
- **Use under a predecessor name counts.** A call of a feature under an earlier name (a renamed command, tool, script or hook), found by following its history as the scan dates it, is use of the feature, classified the same way.
- **Audits are not use.** Drop every session that loaded feature-backpressure, and every session that orchestrated an audit run by it, each with its sub-agents' transcripts, even when it also did real work: their greps and dry runs touch every feature.
- **A message is not use.** Docs, or an error or refusal message that points users at a feature (`rerun with --force`), make it reachable but show no one using it. Count how often that special case happens (how often the refusal fires in transcripts or logs) as the feature's chances, and the feature's own calls as its use.
- **A feature with build calls and no use** is dev-only, whether a command or an option: its verdict is **measure**, since its users are the people building it and only their value rating settles it. A feature with no calls anywhere is still judged for cut.
- **Config keys count the homes or projects that set them**: a key set to a value other than its default is used at that chance. A key none of them sets is unused, and a key every one of them sets to the same value is a constant: its verdict is cut, with that value as the default.
- **Hooks count outcomes**: each pass and each fail, not each call. A guard that has never failed may be idle or may be working: its verdict is **measure**, with the user's value rating as the signal it waits for.
- **A cross-cutting rule is one feature.** Judge a rule that spans many commands, such as `--dry-run` on every mutating command, as a whole, so it isn't cut piece by piece.

## Feature Ledger

Each project keeps its decisions in `docs/feature-backpressure.md`, one Markdown table at that fixed path, so the user answers each unknown once. Create it with its first row:

```markdown
# Feature backpressure ledger

| Feature | Verdict | Value | Reason | Date | Revisit when |
| --- | --- | --- | --- | --- | --- |
| `export --format csv` | deferred | unsure | every request names JSON | 2026-11-26 | an issue asks for CSV |
| `sync --watch` | decline | low | one request, and cron covers it | 2026-11-26 | a second user asks |
| usage counter on `report` | measure first | - | no evidence of use yet | 2026-11-26 | 30 days of the counter |
| `plugin` config key | build | - | groundwork for plugins | 2026-11-26 | the plugins spec starts |
| `init` command | keep | user | core setup path | 2026-12-01 | - |
```

One row per decided feature. **Verdict** holds a proposal verdict, **deferred** for an extra a build-smaller verdict left out, or an audit verdict. **Value** holds the user's rating, `user` when the user gave the verdict itself in an audit's answer round, or `-` when they weren't asked. The rows it holds:

- **decline** verdicts, and the **deferred** extras of a build-smaller verdict, with why, so they aren't proposed again until their revisit condition comes up.
- **measure first** and **measure** rows, whose revisit condition names the signal they wait for.
- **build** and **build smaller** rows, including groundwork built for work not yet started: reason "groundwork for X", revisit when X starts.
- **audit verdicts** the user gave, in the answer round or the grilling, so the next audit skips them.

The ledger stays current by these rules:

- The change that acts on a verdict (a cut, a shrink, a merge, a deferred extra built) updates its row in the same commit.
- Proposal mode rewrites a deferred row as **build** when it adds that extra back.
- An audit skips settled rows until their revisit condition comes up, re-checks any row dated before its feature's last commit, and drops the rows for features that no longer exist.
- A row's verdict covers its feature as it stood on the row's date, with the options, modes and enum values it had then: the audit skips those with it. An option, mode or enum value added after that date has no row, so the audit judges it like any other feature, and the parent's row is re-checked, since it now predates the parent's last commit.
- Only a hard-to-reverse decision with a real trade-off also gets an ADR: call the Skill tool with "domain-modeling" to write it, and point the row's reason at it.

## Checklist

- [ ] The ledger was read first, and no declined or deferred item came back without its revisit condition
- [ ] Every part of the proposal has its cost, lines and spread side by side, and its use, with the use's source
- [ ] Value came from the user, asked only where cost and use left a part undecided, and never for a high-confidence cut
- [ ] The report ends on exactly one verdict, with deferred extras or the settling evidence named
- [ ] The ledger holds a row for every verdict
- [ ] An audit applied the ledger's audit rules, listed each option, mode and enum value under its parent with its own verdict, following a cut or merged parent, gave every feature in scope a use case, `Inferred:` where its sources don't state it, and one verdict with its cost and use, decided once and carried unchanged to its card and the answer round, graded each candidate's confidence with the criteria that held, ranked its report's cards by cost alone, capped at 10 with a count of the rest, listed high-confidence cuts for approval only outside the cap, and ended on one answer round, and saved the full feature list beside the report
- [ ] Every answer from the answer round is a ledger row: verdict, `user`, date and reason; a `no` to an approve-only cut was grilled, its row marked as an override, and its failed criterion named in the closing summary
- [ ] No cut is made without the user's approval, and each approved cut ships as its own change
