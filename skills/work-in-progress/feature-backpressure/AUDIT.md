# Audit Mode

Run it when the user asks to audit a project's features, or one module or path of them. It uses the skill's definitions of feature, cost, use, value and the ledger. An audit only reports: it gives each feature one verdict with its evidence, the user approves each cut, and each cut ships as its own change.

## Parts

Every feature gets its own row, listed under its parent:

- A command's or screen's **options**: its flags and settings. A second spelling of one (`-v` for `--verbose`) is an option of its own.
- A **mode** a command enters when an argument is passed or omitted (`git commit` without `-m` opens an editor) sits under its command, like an option.
- A **config key** read by one feature sits under that feature; one read by many sits under the config file that holds it.
- An **enum value**, one of a fixed set an option or key takes (an export format of csv, xls or txt), sits under that option.
- A **physical control or gesture** that several scenes share is one feature with one verdict, listed once at the top level, whatever it does in each scene.
- Other positional arguments and output format are part of their command: their cost and use count toward it, with no row of their own.

A child gets its own verdict, and follows its parent when the parent is cut or merged, since the parent's removal takes the child with it.

## Steps

1. **Read the ledger.** Skip each row whose revisit condition hasn't come up, with the children its feature had on the row's date. Re-check a row dated before its feature's last commit, which covers a parent that gained a child since, and drop rows for features that no longer exist.
2. **Scan the scope.** List every feature in it that a user reaches, each child under its parent. Date each by when it first appeared, following renames and moves.
   Give each a **use case**: one or two sentences on who uses it and for what, read from its help text, docs, tests and code, so the user knows what it is without opening its docs or the app. When those sources don't state its purpose, the use case is your reading: start it with `Inferred:`.
   When the product's use leaves no record (a physical product, or an app with no telemetry, usage log or transcripts), end the scan by sending the question round of **Use that leaves no record** below.
3. **Measure cost and use** for each, by the skill's evidence sources and **Counting use** below, and rank the features by cost (**Ranking** below).
4. **Decide each feature's verdict once**: the first that fits, in this order. The card, the approve-only list, the answer round and the saved list all carry this one verdict, because verdicts decided in separate steps came out disagreeing.
   1. **trivial**: another name for an existing feature (an alias, a second spelling, a `--no-` form that only turns off an on-by-default flag), with no branches, docs or tests of its own. Count it and move on. Anything with logic of its own is weighed, however small: a `--no-` flag that skips a check has logic.
   2. **merge**: another feature does the same job, in the project or in a standard, maintained tool outside it. Fold it into that one, and name the tool to switch to. It comes before cut, since naming the replacement tells users where to go.
   3. **measure**: its use is unknown, or it is used, but lightly for a feature near the top of the ranking. Name the signal it waits for and where that would come from; for a used feature, that is the user's value rating, since use alone doesn't show that a costly feature earns its cost. A feature used at most of its chances is kept, however costly.
   4. **cut**: it has a real cost, and no use across chances where the evidence would have shown it.
   5. **shrink**: it is used, but some of its own parts (a positional argument, an output format) are not; those parts go. An unused child is a cut of its own.
   6. **keep**: it is used, at a cost its use carries.

   Use is unknown, not zero, when the evidence couldn't have seen it. A feature whose only calls came from building it serves its builders, and only their value rating shows what it is worth: measure.

   Judge a guard that has never failed by the mistake it catches:
   - **keep** when that mistake can still happen and the guard is cheap;
   - **cut** when it can no longer happen;
   - **measure** when nobody can tell, or when the guard ranks near the top by cost.

   When the feature is an error path or escape hatch (a `--force`, a skip flag) that works around something the app could resolve itself, give the design change alongside the verdict: fix the cause, and drop the escape hatch.
5. **Grade confidence** in each candidate's verdict by its criteria below, and list which held: **high** when every one holds, **medium** when some do, **low** when the evidence is too thin to test most of them. Confidence rests on evidence rather than a stated percentage, which a model doesn't calibrate. A high-confidence cut is a clear cut: the report lists it for approval only, with no value rating. Every other candidate gets a card.
   - **cut**: zero use across its chances; no caller in code, docs, scripts or CI; no ledger row naming it groundwork.
   - **merge**: the other feature does the whole job; it is the project's own or a standard, maintained tool; no caller depends on a difference between the two.
   - **shrink**: the parts that go have zero use across their chances and no caller; the parts that stay have evidenced use.
   - **measure**: every evidence source was checked; the named signal can be gathered.
6. **Write the report and save the list**, as [HTML-REPORT.md](HTML-REPORT.md) specifies. Open the report, and ask the user to reply to its answer round.
7. **Take the answers.** The user replies in shorthand, naming each item by its number, then a verdict word with an optional reason: `1 keep: core setup path  2 keep  3b cut`. For an approve-only cut, `yes` means cut and `no` opens it for grilling (step 8). Write each answer to the ledger as it comes: the verdict, Value `user`, today's date, and the user's reason, or the answer round's when they gave none. A measure answer takes the card's signal as its revisit condition. An item the reply leaves out stays open, with no row.
8. **Grill** through any item the user questions, and each approve-only cut answered `no`: question the user about it, one question at a time with your recommended answer, until the decision settles. Ask them to rate its value, and write the decision to the ledger as it is made.
   A `no` overrides a high-confidence verdict, so grill for what the evidence missed (a caller the audit couldn't see, planned work, a reason for the feature), and start the row's reason with `overrides high-confidence cut:` and that finding. In your closing summary, name the cut criterion that failed and suggest how it could change, since an override shows where the criteria miss.

The audit is done when every feature in scope has its use case and one verdict with its cost and use, every candidate has its confidence and the criteria that held, the report and the full list are saved, each answer and grilling decision is in the ledger, and each override's failed criterion is named in the closing summary.

## Ranking

Rank features by cost: compare seams crossed, then interfaces, then files, then classes and functions, and break a tie on lines. Spread leads because it is what every later change pays for, and a fixed order lets two runs on the same input rank alike. The measure verdict and the report's cards both use this ranking.

## Use that leaves no record

The issue tracker and reachability still count here, but often only the user knows what gets used:

- **Send one question round as soon as the scan is done**, before you measure use or decide a verdict. Ask, for example, "Which of these games and modes did you play in the last 90 days?", then list every scene, mode or screen in scope, those a playtest note covers included. It is the only question about use: no undecided feature gets one of its own.
- **Then finish the audit.** With a question tool, ask through it and use the answers. Without one, send the round as a message of its own, before your next tool call, and go on to the verdicts in the same turn. Then make that same round, in full, the first thing in the closing summary, above any verdict, since the user may never see a message sent mid-turn. What no answer or other source covers stays at unknown use. When an answer comes after the verdicts, decide the features it names again, and update the report and the full list, where every item keeps its number.
- **Playtest notes, and commit messages that record a playtest, count as the user's knowledge.** Cite the note or commit as the source. It shows use of what it says was played, and no more: what it leaves out is still unknown use. A playtest is people playing the product; a developer trying a change on the device is still build.
- **A measure verdict's signal may be a device-side record**, such as a boot reason or a play counter for each scene: the device's version of telemetry. Only propose it.

## Counting use

Count what shows a feature serving someone, not what touches it:

- **A chance is each time the feature's trigger happened**: each run of its parent, for a child; each time its workflow step came up, for a command run once per unit of work; each install or project, for a setup command or a config key; each session that worked in the project, for any other feature. Every count, verdict and criterion uses chances this one way, so a feature rare by design reads by its use per chance and its outcomes (backups restored, projects created), not by a low raw count. Its card says it is rare by design.
- **Classify each call by what it did, not by who made it.** A call that uses a finished feature to get a job done is use, whoever made it, under the feature's current name or an earlier one. A call that exercises the feature while it is being built (trying, testing or verifying a change to its own code, in any session that changed that code by any means) is build, and is dropped.
- **Sessions that ran this skill are not use.** An audit's greps and dry runs touch every feature in passing, and picking its real calls apart from its probes is where runs disagreed, so leave out each such session whole, with its subagents.
- **A pointer is not use.** Docs, or an error or refusal message that tells users to reach for a feature, make it reachable and count as its callers, but show no one using it. Count how often the message fires as the feature's chances, and the feature's own calls as its use.
- **Config keys count the installs or projects that set them** to a value other than the default. A key none of them sets is unused; a key every one sets to the same value is a constant, cut with that value as the default.
- **Guards count outcomes**: each pass and each fail, not each call.
- **A cross-cutting rule is one feature.** Judge a rule that spans many commands, such as `--dry-run` on every mutating command, as a whole, so it isn't cut piece by piece.
