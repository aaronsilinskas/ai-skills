# Add-project mode

`/setup-home add <path>` registers one more project: its **Page**, its **README link** in `projects/README.md`, and its **Folder access** entry.
Follow this file in place of steps 2 to 6 of `SKILL.md`.
The summary still goes out in a turn of its own, the questions are still batched with their drafts, and nothing is written until every question is answered, as steps 3 to 5 say; this file names only what differs for one project.
Close with step 7.

## Before exploring

1. Run all of `SKILL.md`'s **Prerequisites**, as in a full run: `nested.sh`, `new-home.sh`, then both `prereqs.sh` calls of **Checks**.
2. With no path after `add`, ask the user for the project's folder.
3. A home with no registry yet can't take a project: when `sh "<this skill's folder>/scripts/registry.sh" readme --check` prints `absent`, or the **New home** check prints `new home`, tell the user to run `/setup-home` first, and stop.

## Refusals

This prints the first refusal that applies, as `refused:` and the reason, or `ok`; pass the path as given, quoted so the shell keeps a leading `~`:

```sh
sh "<this skill's folder>/scripts/add-check.sh" "<the path>"
```

It refuses a path that isn't a git checkout's root, any checkout of the home's own repo, a path inside the home, and a checkout whose `origin` is not a GitHub repo `gh` reaches.
A refusal ends the run with its reason, and writes nothing.

On `ok`, read the project's **facts**, passing the path the same way:

```sh
sh "<this skill's folder>/scripts/registry.sh" facts "<the path>"
```

It prints the values its page would hold, `path`, `github` and `public`, and `name`, the page name.
An exit 1 there, such as `gh` failing since the check, is a refusal too, with the reason it printed.

## Explore

Read only the three parts, not the other sections, and skip the issue tracker: no part here depends on it.

- **Page**: `sh "<this skill's folder>/scripts/registry.sh" page --check "<the path>"` prints `in step: <name>` for the readable page whose `path` names the project's folder, `missing:` when there is none, or `taken:` for a taken page name.
- **README link**: `sh "<this skill's folder>/scripts/registry-link.sh" --check <name>` prints `linked` (in step) or `missing`; `<name>` is the one `page --check` printed when in step, and the facts' `name` otherwise.
- **Folder access**: first run `sh "<this skill's folder>/scripts/settings.sh" shape`; a `finding:` makes the part a finding with no edit, as in **Settings**.
  Otherwise pass `settings.sh dirs` the facts' `path` alone; it names the same folder as an existing page's `path`, since folders compare in any form.
  The folder is held when the read prints no `missing:` line.
  Ignore every `extra:` line: it names another project's entry, which the full run audits.

A project whose three parts are all in step is **registered**: say so, and write nothing.
A taken page name is a finding with no write, as **Project registry** lists it, and the run writes nothing for this project.
Otherwise each part that is missing is proposed in its own question with its draft:

- the **Page**, from [seeds/project-page.md](seeds/project-page.md), which `registry.sh page --print "<the path>"` prints in full;
- its **README link**, shown as `sh "<this skill's folder>/scripts/registry-link.sh" --print <name> | diff -u projects/README.md -`; the link is written only when the page exists or its part was confirmed;
- its folder's entry appended to `permissions.additionalDirectories`, shown as the `settings.sh --print add-dir` diff, or the settings file's shape as a finding.

Word the questions as "Create `projects/<name>.md` for `<github>`?", "Link `<name>` in `projects/README.md`?" and "Open `<path>` to sessions started in the home?", each with **Yes** (recommended) and **No**.

## Summary

The summary's first line, in place of the tracker line, is `Project: <github> at <path>`, with the facts' `github` and `path`, such as `Project: acme/widgets at ~/<folder>`.
Its table has one row per part: Project registry's **Page** and **README link**, and Settings' **Folder access**.
The **Page** row's Notes name the page file, `projects/<name>.md`, and, when `<name>` differs from the folder's name, say the page is named after the GitHub repo, not the folder.
Whether the project's page agrees with GitHub, and every other page and settings entry, are the full run's to audit: the summary leaves them out, and this mode proposes no change to them.

## Write

Write each confirmed part in this order; `<path>` is the facts' `path`:

```sh
sh "<this skill's folder>/scripts/registry.sh" page "<the path>"
sh "<this skill's folder>/scripts/registry-link.sh" <name>
sh "<this skill's folder>/scripts/settings.sh" add-dir "<path>"
```

Record each output as step 6 says: `already held:` as skipped, `changed since read:` under **Left for you**.

**The project's repo is read only.** Against it, this mode runs only `git -C <folder>` reads and `gh repo view`: every file it writes is in the home, and it runs no `gh label` command, since a project's own setup belongs to that project.

Done when the run is refused or stopped with its reason, or each of the three parts is in step, written, declined, or a finding recorded for the end report.
