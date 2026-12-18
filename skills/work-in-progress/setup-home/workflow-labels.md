# Workflow labels

The home's repo, and each registered project's, holds every workflow label, as its seed has it, and the home's `docs/agents/workflow-labels.md` lists them with the role each marks.
The label set's seed is [seeds/workflow-labels.json](seeds/workflow-labels.json): the triage roles, `idea` and the `wayfinder:*` labels, each with its colour and description; `wontfix` is in it with GitHub's default colour and description, so a repo created without GitHub's default labels gets it too.
No part deletes a label: one the seed no longer holds, such as a retired workflow label, stays in the repo, so the issues that carry it keep it, and the reads neither count nor report it.
The doc's seed is [seeds/workflow-labels.md](seeds/workflow-labels.md).

**Tracker gate.** The home's parts run only when the tracker is **GitHub Issues**.
On any other tracker they are **skipped**: they run none of their reads or writes, and the summary marks both **skipped**, because the tracker is not GitHub Issues.

Two parts for the home, each proposed and confirmed on its own: the **labels** and the **doc**; then one **project labels** part per registered project, below.

**Triage names.** `/setup-matt-pocock-skills` lets a home rename its triage labels, so the five triage-role labels in the seed take the home's names from `docs/agents/triage-labels.md`, when it exists; colours and descriptions always come from the seed.
The **label set** is the seed with these names applied.

`scripts/labels.sh` makes every read, preview and write of this section, with `python3`; it reads the seeds, `triage-labels.md` and the repo's labels itself, names matching ignoring letter case and colours compared lowercased.
When `gh` fails, it prints `labels.sh:` and gh's message and exits 1: record that as a finding of the part.

**Read the labels**, in a call of this section's own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --check
```

It prints `missing: <name>` for each label the repo lacks, the **missing set**, then `differs: <name>` for each whose colour or description is not the seed's, the **differing set**, or `ok` when the part is in step.
The summary's Notes count each set, such as "7 missing, 4 differ".

**Propose the labels** in one question, never one per label, whose preview is this command's output as it prints it, a table of each create and update with the current and seed values, then each command as it will run:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --print
```

The question's wording names each half it holds:

- only creates: "Create these N labels?", with the options **Yes** (recommended) and **No**;
- only updates: "Update these N labels to the seed's colour and description?", with **Yes** (recommended) and **No**;
- both: "Create these N labels, and update these M to the seed's colour and description?", with **Create and update** (recommended), **Create only** and **Neither**, so the update stays its own yes or no.

Labels are shared by the whole repo, so the table shows exactly what each update replaces.
On a declined update, the end report notes it once under **Left for you**, as one line naming the labels left as they are.

**Read the doc.** Its **draft** is the doc seed with the home's triage names, its table padded again to fit; this prints `absent`, `in step` or `differs`, comparing the file with the draft byte for byte:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --check
```

**Propose the doc** in its own question, whose preview is `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --print`, the new file when absent, or that output piped to `diff -u docs/agents/workflow-labels.md -` when it differs.

**Write the labels** after confirmation, with no flag for **Yes** or **Create and update**, or with `--create-only` for **Create only**:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh"
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --create-only
```

It creates the missing set without `--force`, so an existing label changes only through a confirmed update, and verifies every label with one more `gh label list`, ending on `verified: <n> of <m> labels`: the write succeeded when the two numbers are equal.
Record each `failed:` and `not verified:` line as a failed command for the end report.

**Write the doc** after confirmation: `--doc` when the read printed `absent`, and `--doc --replace` when it printed `differs`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --doc --replace
```

**Project labels.** Each `readable:` page of `registry.sh pages` but the home's is a part, its row's Part `Labels: <page name>`, with the page's `path` as `<folder>` and `github` as `<github>`.
Its gate is the project's own tracker, `sh "${CLAUDE_SKILL_DIR}/scripts/tracker.sh" "<folder>"`: on `other` or `no folder` the part is **skipped**, its Notes saying the project's tracker is not GitHub Issues or its folder is missing.
Otherwise it is the home's labels part run against the project: add `--project "<folder>" -R <github>` to each labels call above but the `--doc` ones, such as `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --check --project "<folder>" -R <github>`, which takes the triage names from the project's own `docs/agents/triage-labels.md` and reads and writes that repo's labels.
Ask one question per project, worded as the home's with `<github>` named, and write and verify it as the home's.
It writes no file, so the project's repo files are never touched.

Done when the home's parts are skipped on a tracker other than GitHub Issues, or when every label in the label set exists in the repo, each differing label is updated or its update declined, as the script's verifying list shows, and `docs/agents/workflow-labels.md` equals its draft or its part was declined; and each project labels part is skipped, or holds the label set likewise.
