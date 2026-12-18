# Add-project mode

`/setup-home add <path>` registers one more project: its **Page**, its **README link**, its page's **Check** key, its **Folder access** entry, and its **Labels** in its GitHub repo.
Follow this file in place of steps 2 to 6 of `SKILL.md`; the summary, the batched questions with full drafts, and confirming everything before any write work as those steps say.
Close with step 7.

## Before exploring

1. Run all of `SKILL.md`'s **Prerequisites**.
2. With no path after `add`, ask the user for the project's folder.
3. When the home is new or has no `projects/README.md`, tell the user to run `/setup-home` first, and stop.

## Refusals

Refuse, with the reason and no write, the first of these that applies to the folder, a leading `~` expanded:

- it is not a git checkout's root (`git -C <folder> rev-parse --show-toplevel` is not the **Same folder**);
- it is a checkout of the home's own repo (its `git rev-parse --git-common-dir`, resolved with `pwd -P`, is the home's);
- it is inside the root or the home's main checkout;
- the **Origin URL** pipeline prints no `owner/repo`, or `gh repo view <owner/repo>` can't reach it, with gh's first line.

Otherwise read the project's **facts**, as [project-registry.md](project-registry.md) defines them, and its page name.

## Explore

Read only these parts, not the other sections or the home's tracker:

- **Page**: in step when a readable page's `path` is the **Same folder**; a **taken page name** when `projects/<page name>.md` exists but names another folder; missing otherwise.
- **README link**: in step when `projects/README.md`'s `## Pages` list links the page: the in-step page's name, or the page name.
- **Check**: as **Check** in [project-registry.md](project-registry.md), for this page.
- **Folder access**: as in [settings.md](settings.md), for this folder only; an entry for another project is the full run's to audit.
- **Labels**: as **Project labels** in [workflow-labels.md](workflow-labels.md), for this project.

A project whose every part is in step, or **Labels** skipped, is already **registered**: say so and write nothing.
A taken page name is a finding, and the run writes nothing for this project.
Otherwise propose each missing part, and **Labels** when it differs, in its own question:

- "Create `projects/<name>.md` for `<github>`?", the filled [seeds/project-page.md](seeds/project-page.md);
- "Link `<name>` in `projects/README.md`?", the README's diff;
- "Set `check: <command>` on `projects/<name>.md`?", naming where the command was found, or the several-candidate question of **Check**;
- "Open `<path>` to sessions started in the home?", the settings file's diff;
- the **Labels** question worded as [workflow-labels.md](workflow-labels.md) words it, naming `<github>`.

Each takes **Yes** (recommended) and **No**, but **Labels**, which takes its own options.
The link and the `check` line are written only when the page exists or its part was confirmed.

## Summary

The summary's first line, in place of the tracker line, is `Project: <github> at <path>`.
Its table has one row per part above, **Labels**' Notes counting missing and differing labels.
The **Page** row names `projects/<name>.md`, and, when `<name>` differs from the folder's name, says the page is named after the GitHub repo.
Every other page, settings entry and project's labels are the full run's to audit; this mode leaves them out and changes none of them.

## Write

Write the page, then the link, the `check` line, the settings entry and the labels.

**The project's files are read only.** Against its folder, this mode runs only `git -C <folder>` reads and reads of its `docs/agents/` files and its check candidates' files: every file it writes is in the home.
Against its GitHub repo it runs `gh repo view`, `gh label list`, and the confirmed label creates and edits.

Done when the run is refused or stopped with its reason, or every part is in step, skipped, written, declined, or a finding recorded for the end report.
