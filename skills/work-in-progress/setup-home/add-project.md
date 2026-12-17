# Add-project mode

`/setup-home add <path>` registers one more project: its **Page**, its **README link** in `projects/README.md`, its page's **Check** key, its **Folder access** entry, and its workflow **Labels** in its GitHub repo.
Follow this file in place of steps 2 to 6 of `SKILL.md`.
The summary still goes out in a turn of its own, the questions are still batched with their drafts, and nothing is written until every question is answered, as steps 3 to 5 say; this file names only what differs for one project.
Close with step 7.

## Before exploring

1. Run all of `SKILL.md`'s **Prerequisites**, as in a full run: `nested.sh`, `new-home.sh`, then both `prereqs.sh` calls of **Checks**.
2. With no path after `add`, ask the user for the project's folder.
3. A home with no registry yet can't take a project: when `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --check` prints `absent`, or the **New home** check prints `new home`, tell the user to run `/setup-home` first, and stop.

## Refusals

This prints the first refusal that applies, as `refused:` and the reason, or `ok`; pass the path as given, quoted so the shell keeps a leading `~`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/add-check.sh" "<the path>"
```

It refuses a path that isn't a git checkout's root, any checkout of the home's own repo, a path inside the home, and a checkout whose `origin` is not a GitHub repo `gh` reaches.
A refusal ends the run with its reason, and writes nothing.

On `ok`, read the project's **facts**, passing the path the same way:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" facts "<the path>"
```

It prints the values its page would hold, `path`, `github` and `public`, and `name`, the page name.
An exit 1 there, such as `gh` failing since the check, is a refusal too, with the reason it printed.

## Explore

Read only the five parts, not the other sections, and skip the home's issue tracker: only **Labels** depends on a tracker, the project's own.

- **Page**: `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --check "<the path>"` prints `in step: <name>` for the readable page whose `path` names the project's folder, `missing:` when there is none, or `taken:` for a taken page name.
- **README link**: `sh "${CLAUDE_SKILL_DIR}/scripts/registry-link.sh" --check <name>` prints `linked` (in step) or `missing`; `<name>` is the one `page --check` printed when in step, and the facts' `name` otherwise.
- **Check**: when **Page** is in step, `sh "${CLAUDE_SKILL_DIR}/scripts/check-key.sh" --check projects/<name>.md`; when it is missing, the page it proposes, `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --print "<the path>" | sh "${CLAUDE_SKILL_DIR}/scripts/check-key.sh" --check -`.
  The part is in step on `set:`, and otherwise follows **Check** in [project-registry.md](project-registry.md): the same detection, the same draft, `check: none` when no candidate is found, and a finding listing the candidates, with `check` unset and no question asked, when there are several.
- **Folder access**: first run `sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" shape`; a `finding:` makes the part a finding with no edit, as in **Settings** ([settings.md](settings.md)).
  Otherwise pass `settings.sh dirs` the facts' `path` alone; it names the same folder as an existing page's `path`, since folders compare in any form.
  The folder is held when the read prints no `missing:` line.
  Ignore every `extra:` line: it names another project's entry, which the full run audits.
- **Labels**: **Project labels** in [workflow-labels.md](workflow-labels.md), for this one project, with the facts' `github`.
  Its gate is `sh "${CLAUDE_SKILL_DIR}/scripts/tracker.sh" "<the path>"`: on `other` the part is **skipped**, because the project's tracker is not GitHub Issues.
  Otherwise read it with `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --check --project "<the path>" -R <github>`, which prints as the home's labels read does, the triage names taken from the project's own `docs/agents/triage-labels.md`; a `labels.sh:` failure is a finding of the part.

A project whose five parts are all in step, or **Labels** skipped, or **Check** a finding with several candidates, is **registered**: say so, write nothing, and list that finding under **Left for you**.
A taken page name is a finding with no write, as **Project registry** ([project-registry.md](project-registry.md)) lists it, and the run writes nothing for this project.
Otherwise each part that is missing, or for **Labels** differs, is proposed in its own question with its draft:

- the **Page**, from [seeds/project-page.md](seeds/project-page.md), which `registry.sh page --print "<the path>"` prints in full;
- its **README link**, shown as `sh "${CLAUDE_SKILL_DIR}/scripts/registry-link.sh" --print <name> | diff -u projects/README.md -`; the link is written only when the page exists or its part was confirmed;
- its page's **Check** key, shown as `sh "${CLAUDE_SKILL_DIR}/scripts/check-key.sh" --print projects/<name>.md | diff -u projects/<name>.md -` when **Page** is in step, and as `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --print "<the path>" | sh "${CLAUDE_SKILL_DIR}/scripts/check-key.sh" --print -`, the whole page, when it is missing; the key is written only when the page exists or its part was confirmed, so skip its write when the page part was declined;
- its folder's entry appended to `permissions.additionalDirectories`, shown as the `settings.sh --print add-dir` diff, or the settings file's shape as a finding;
- its **Labels**, in one question whose preview is `sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --print --project "<the path>" -R <github>`.

Word the first four questions as "Create `projects/<name>.md` for `<github>`?", "Link `<name>` in `projects/README.md`?", "Set `check: <command>` on `projects/<name>.md`?", naming where the command was found, and "Open `<path>` to sessions started in the home?", each with **Yes** (recommended) and **No**.
Word the **Labels** question as [workflow-labels.md](workflow-labels.md) words the home's, naming `<github>`, such as "Create these N labels in `<github>`?", with the same options.

## Summary

The summary's first line, in place of the tracker line, is `Project: <github> at <path>`, with the facts' `github` and `path`, such as `Project: acme/widgets at ~/<folder>`.
Its table has one row per part: Project registry's **Page**, **README link** and **Check**, Settings' **Folder access**, and Workflow labels' **Labels**, its Notes counting the missing and differing labels as the home's row does.
The **Page** row's Notes name the page file, `projects/<name>.md`, and, when `<name>` differs from the folder's name, say the page is named after the GitHub repo, not the folder.
Whether the project's page agrees with GitHub, and every other page, settings entry and project's labels, are the full run's to audit: the summary leaves them out, and this mode proposes no change to them.

## Write

Write each confirmed part in this order; `<path>` is the facts' `path`:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page "<the path>"
sh "${CLAUDE_SKILL_DIR}/scripts/registry-link.sh" <name>
sh "${CLAUDE_SKILL_DIR}/scripts/check-key.sh" projects/<name>.md
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" add-dir "<path>"
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --project "<the path>" -R <github>
sh "${CLAUDE_SKILL_DIR}/scripts/labels.sh" --create-only --project "<the path>" -R <github>
```

Run the labels write with no flag for **Yes** or **Create and update**, or with `--create-only` for **Create only**; it creates without `--force` and ends on `verified: <n> of <m> labels`, as the home's labels write does.
Pass `check-key.sh` the confirmed command as its last argument when the user edited the draft.
Record each output as step 6 says.

**The project's files are read only.** Against its folder, this mode runs only `git -C <folder>` reads and reads of its `docs/agents/` files and of the files `check-key.sh` looks in for candidates: every file it writes is in the home.
Against its GitHub repo it runs `gh repo view` and, for **Labels**, `gh label` reads and the confirmed creates and edits; labels are the repo's GitHub state, not its files.

Done when the run is refused or stopped with its reason, or each of the five parts is in step, skipped, written, declined, or a finding recorded for the end report.
