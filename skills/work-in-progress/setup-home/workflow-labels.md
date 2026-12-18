# Workflow labels

The home's repo, and each registered project's, holds every workflow label as its seed has it, and the home's `docs/agents/workflow-labels.md` lists them with the role each marks.
The labels' seed is [seeds/workflow-labels.json](seeds/workflow-labels.json); it holds `wontfix` so a repo created without GitHub's default labels gets it too.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).

**Tracker gate.** The home's parts run only when the home's tracker is **GitHub Issues**; otherwise both are **skipped**, with no reads or writes.

**Triage names.** A repo may rename its triage labels in its `docs/agents/triage-labels.md`: the table row whose first cell holds a role's seed name in backticks gives the repo's name in its second cell, backticks stripped.
The **label set** is the seed with these names applied; colours and descriptions always come from the seed.

## Labels

Read the repo's labels:

```sh
gh label list -R <owner/repo> --limit 1000 --json name,color,description
```

Names match ignoring letter case, colours compare lowercased, and descriptions compare exactly.
The **missing set** is each label in the set the repo lacks, and the **differing set** each whose colour or description is not the seed's.
A label the seed doesn't hold, such as a retired one, is never counted, changed or deleted, so the issues that carry it keep it.
Empty output is an empty list. When `gh` fails, the part is a finding, with gh's message.
When the part would change labels, check `gh repo view <owner/repo> --json viewerPermission`: anything but `WRITE`, `MAINTAIN` or `ADMIN` makes the part a finding, since every command would fail.

Propose the labels in one question, never one per label.
Its preview is a table of each create and update with the current and seed values, then each command as it will run:

```sh
gh label create <name> -R <owner/repo> --color <colour> --description "<description>"
gh label edit <name> -R <owner/repo> --color <colour> --description "<description>"
```

Word the question by what it holds:

- only creates: "Create these N labels?", with **Yes** (recommended) and **No**;
- only updates: "Update these N labels to the seed's colour and description?", with **Yes** (recommended) and **No**;
- both: "Create these N labels, and update these M to the seed's colour and description?", with **Create and update** (recommended), **Create only** and **Neither**.

Create without `--force`, so an existing label changes only through a confirmed update.
After the commands, read the labels again: each label run must now match its seed, and each that doesn't is a failed command for the end report.

## Doc

The doc's **draft** is the doc seed with each renamed role's backticked name replaced by the repo's, and the table's columns padded again so each column is as wide as its widest cell.
Propose it when `docs/agents/workflow-labels.md` is absent or not equal to the draft.

## Project labels

Each readable page but the home's is a part, `Labels: <page name>`, against its `github` repo, with the triage names from the project's own `docs/agents/triage-labels.md`.
Its gate is the project's tracker, classed from its own `docs/agents/issue-tracker.md` as the home's is: the part is **skipped** when the tracker is **other**, the file is absent, or the `path` is no folder, saying which.
Otherwise run it as the home's **Labels**, one question per project naming `<github>`.
It writes no file, so the project's repo files are never touched.

Done when each part is skipped, a recorded finding, declined, or in step as the second read shows, each declined update recorded.
