# Add-project mode

`/setup-home add <path>` registers one more project: its **Page**, its **README link**, its page's **Check** key, its **Folder access** entry, and its **Labels** in its GitHub repo.
Follow this file in place of steps 1 to 5 of `SKILL.md`, whose steps 2 to 4 and **Rules** still apply as written; close with step 6.

## Before exploring

1. Run all of `SKILL.md`'s **Prerequisites**.
2. With no path after `add`, ask the user for the project's folder.
3. When the home is **new**, with no home's page (see [project-registry.md](project-registry.md)), or has no `projects/README.md`, tell the user to run `/setup-home` first, and stop.

## Refusals

Refuse, with the reason and no write, the first of these that applies to the folder, a leading `~` expanded:

- it is not a git checkout;
- it is not its checkout's root (`git -C <folder> rev-parse --show-toplevel` is not the **Same folder**);
- it is a checkout of the home's own repo (its `git rev-parse --git-common-dir`, resolved with `pwd -P`, is the home's);
- it is inside the root or the home's main checkout;
- the **Origin URL** pipeline prints no `owner/repo`, or `gh repo view <owner/repo>` can't reach it, with gh's first line.

Then read the project's **facts** and page name, as [project-registry.md](project-registry.md) defines them; a read that fails there is a refusal too.

## Explore

Read only these parts:

- **Page**: in step when a readable page's `path` is the **Same folder**; a finding on a **taken page name**, and the run writes nothing for this project; missing otherwise.
- **README link**: in step when `projects/README.md`'s `## Pages` list links the page: the in-step page's name, or the page name.
- **Check**: as **Check** in [project-registry.md](project-registry.md), for this page.
- **Folder access**: as in [settings.md](settings.md), for this folder alone; an entry for another project is the full run's to audit.
- **Labels**: as **Project labels** in [workflow-labels.md](workflow-labels.md), for this project.

A project whose every part is in step, or **Labels** skipped, is already **registered**: say so and write nothing.
Otherwise ask each missing part, and **Labels** when it differs, with **Yes** (recommended) and **No**; **Labels** takes the options [workflow-labels.md](workflow-labels.md) gives.
Name the page file, the `<github>` repo, the folder and, for **Check**, where the command was found.

## Summary

The summary's first line, in place of the tracker line, is `Project: <github> at <path>`.
Its table has one row per part above.
The **Page** row names `projects/<name>.md`, and, when `<name>` differs from the folder's name, says the page is named after the GitHub repo.
Every other page, settings entry and project's labels are the full run's to audit; this mode leaves them out and changes none of them.

## Write

Write the page, then the link, the `check` line, the settings entry and the labels.

**The project's files are read only.** Against its folder, this mode runs only `git -C <folder>` reads and reads of its `docs/agents/` files and its check candidates' files: every file it writes is in the home.
Against its GitHub repo it runs `gh repo view`, `gh label list`, and the confirmed label creates and edits.

Done when the run is refused or stopped with its reason, or each part is in step, skipped, written, declined, or a recorded finding.
