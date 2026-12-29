# Audit Report Format

The audit report is one self-contained HTML file: inline CSS, no scripts, no external requests, so it opens from the temp directory anywhere. Write it to `<tmpdir>/feature-audit-<timestamp>.html`, resolving the temp directory from `$TMPDIR`, falling back to `/tmp` (`%TEMP%` on Windows), so each run gets a fresh file and nothing lands in the repo. Save the full list beside it (see **Full list**). Open the report for the user (`open` on macOS, `xdg-open` on Linux, `start` on Windows) and give them both absolute paths.

## Order and cap

- **Candidates** are the features whose verdict is cut, merge, shrink or measure, less the high-confidence cuts, which go to the approve-only list.
- A candidate parent's card carries its children: its options and modes, and the enum values under them. A child whose parent is keep or trivial gets a card of its own, named with its parent (`sync --checksum`, `export --format xls`).
- Rank the cards by cost alone, highest first, whatever their verdict, so the costliest features lead; a parent's cost includes its children's, compared as [AUDIT.md](AUDIT.md)'s **Ranking** says.
- Show the top 10 as cards. Close the list with a count of the candidates left out, by verdict, so the user can ask for the next batch.
- **Approve-only**: every high-confidence cut, outside the cap, after the cards, each named with its parent. One whose parent has a card sits on that card instead.
- **Unreachable**: every entry of [AUDIT.md](AUDIT.md)'s **Unreachable surface** that no ledger row settles, outside the cap, after the approve-only cuts.
- Number the cards, then the approve-only cuts, then the unreachable entries in one sequence, so each answer names its item by number. A child on a parent's card takes a letter after its parent's number (`3a`, `3b`).
- Keeps and trivials get no cards: show each as a count.
- The ledger gets one line: how many rows were skipped as settled, with the children they settle, re-checked, and dropped for features that no longer exist.

## Scaffold

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Feature audit of {{project}}</title>
    <style>
      body { font: 15px/1.5 system-ui, sans-serif; background: #fafaf9; color: #1c1917; margin: 0; }
      main { max-width: 60rem; margin: 0 auto; padding: 2rem 1rem; }
      article { background: #fff; border: 1px solid #e7e5e4; border-radius: 8px; padding: 1rem 1.25rem; margin: 1rem 0; }
      .badge { display: inline-block; padding: 0 .5rem; border-radius: 999px; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; }
      .cut { background: #fee2e2; color: #991b1b; } .merge { background: #ede9fe; color: #5b21b6; }
      .shrink { background: #fef3c7; color: #92400e; } .measure { background: #e0f2fe; color: #075985; }
      .high { background: #dcfce7; color: #166534; } .medium { background: #f5f5f4; color: #44403c; } .low { background: #fafaf9; color: #78716c; border: 1px dashed #a8a29e; }
      .sides { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
      @media (max-width: 40rem) { .sides { grid-template-columns: 1fr; } }
      code { font-family: ui-monospace, monospace; font-size: 13px; }
    </style>
  </head>
  <body>
    <main>
      <header>...</header>
      <section id="candidates">...</section>
      <section id="approve">...</section> <!-- high-confidence cuts, approve only -->
      <section id="unreachable">...</section> <!-- code nothing reaches, by lines -->
      <section id="rest">...</section> <!-- left-out count, keep and trivial counts, ledger line, full list path -->
      <section id="answers">...</section> <!-- the answer round -->
    </main>
  </body>
</html>
```

## Header

The project, the scope audited, the commit, the date, and one line of totals: features found, as parents, options, modes and enum values, the count of each verdict, and how many candidates are high-confidence cuts. When the last audit's list was at hand, one more line: features added and gone since it, each verdict that changed, with the reason, and unreachable entries added and gone. Straight into the cards after it.

## Candidate card

One `<article>` per candidate:

- **Title**: its number, the feature's name as a user types or sees it (`backup restore`), its verdict as a badge, and its confidence as a second badge (`high`, `medium` or `low`). The verdict is the one the skill decided, and the answer round prefills it.
- **Use case**: the feature's use case from the audit's scan, one or two sentences on who uses it and for what, with its `Inferred:` mark when it has one. It sits right under the title, so the user knows what the feature is before weighing it.
- **Cost and use**, side by side in the `.sides` grid. Cost: its lines and its spread on two lines, as the skill's **Cost** defines them, and a few words for any failure mode they miss. Use: the count across its chances, its source, and the window it covers, counted by [AUDIT.md](AUDIT.md)'s **Counting use** rules. For a feature rare by design, say so and give its trigger's rate and its outcomes. For a feature a message points users at, give how often that message fired.
- **Added**: the date of the commit that added it.
- **Action**: one sentence. For a cut, what goes; for a merge, what it folds into, naming the outside tool to switch to when it is one; for a shrink, which parts go; for a measure, the signal it waits for and where it would come from. For an error path or escape hatch the app could resolve itself, a second sentence gives the design change: fix the cause, drop the escape hatch.
- **Confidence**: each of its verdict's criteria, marked held or not held.
- **Value**: the user's rating from the ledger, or "ask".
- **Options**, on a parent's card: each child (option, mode or enum value) whose verdict differs from the parent's as a lettered line, with its use case, verdict, confidence, use and action; the rest as a count. Only a shrink or measure parent has such lines, since the children of a cut or merged parent take its verdict. A high-confidence cut among them is answered yes or no, like the approve-only list.

Prose stays short: one line per field, two sentences at most for the use case. When a card needs a paragraph, the evidence isn't settled yet.

## Approve-only list

One compact line per high-confidence cut: its number, its name with its parent, its use case, its lines, its use in a few words (`0 calls, no caller`), and what goes. It needs only a yes, so it gets no value rating, no confidence criteria and no card.

## Unreachable list

One compact line per entry, most lines first: its number, its name, its lines and files, how the audit checked that nothing reaches it (`only its own test imports it; no registry, manifest or dynamic import names it`), and the question: is this groundwork for something planned? When there are none, say so in one line.

## Answer round

The report ends on one round listing every card, lettered child, approve-only cut and unreachable entry: a table of number, name and verdict with a few words of why, then the whole reply prefilled with those verdicts in a `<pre>` block (`1 measure  2 shrink  2a cut  3 merge ... 12 yes  13 ?`), for the user to copy, edit and send. Under it, one line on the format: a number, then keep, cut, shrink, merge or measure (yes or no for an approve-only cut), then an optional `: reason`. An unreachable entry has no verdict, so prefill it with `?`, for the user to replace with `keep: <the planned work>` or `cut`.

## Full list

Save every feature in scope, keeps and trivials included, to `feature-audit-<timestamp>.md` beside the report: one Markdown table, one row per feature, each child after its parent.

```markdown
| Feature | Parent | Use case | Verdict | Confidence | Evidence |
| --- | --- | --- | --- | --- | --- |
| `sync` | - | A user copies a folder to their backup drive at the end of the day. | keep | - | 41 runs in 38 of 52 sessions, usage log |
| `sync --checksum` | `sync` | Inferred: a user compares files by content rather than by date, to catch changes a timestamp misses. | cut | high | 0 of 41 runs, no caller |
| `export --format xls` | `export --format` | A user hands an export to someone who opens it in Excel. | cut | medium | 0 of 230 runs; a README example passes it |
```

Under it, when there are unreachable entries, a second table holds every one, those a ledger row settles included:

```markdown
| Unreachable | Lines | Files | Check |
| --- | --- | --- | --- |
| `filekit/delta/` | 640 | 9 | only tests/test_delta.py imports it; no registry, manifest or dynamic import names it |
```

Confidence is `-` for keep and trivial. To diff against the last audit, read the newest earlier `feature-audit-*.md` in the temp directory, or the list the user names, and match rows by Feature, or by Unreachable.
