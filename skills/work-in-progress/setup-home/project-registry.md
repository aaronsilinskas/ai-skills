# Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys on a new page, in this order, and then a fourth, `check`:

- `path`: the project's folder, its checkout root, in the form of the home path.
- `github`: the project's GitHub repo as `owner/repo`, GitHub's own answer from `gh repo view`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.
- `check`: the project's check command, run from its checkout's root, or `none` when it has nothing to run.

Other tools add keys of their own as more lines in the same block; this skill reads only its four, so a page with extra keys is in step while those four are.
A page is **readable** when it follows this format, which `scripts/lib.sh`'s `parse_page` checks.
The **page name** is the repo part of the `owner/repo` the project's `origin` names.

`scripts/registry.sh` makes every read, preview and write of this section but the `check` key's, which you make by hand as **Check** says.

**Read**, in calls of this section's own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" pages
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --check
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --check
```

`pages` classes each page as `readable:` or `unreadable:`, marks the **home's page**, the readable page whose `path` names the root, and gives GitHub's answer for each readable one.

For each readable page, and for a home's page that **Page** proposes, read whether its frontmatter sets `check`.
For each page that doesn't, find the **check candidates** in its checkout, its `path`, which you only read:

- `scripts/check.sh`, as `bash scripts/check.sh`;
- each `run:` step in `.github/workflows/` that tests, lints, formats or type-checks, but not one that installs, builds, releases, deploys or publishes, nor one that runs in a subfolder;
- a check, test or lint script in the root's `package.json`, target in its `Makefile` or `justfile`, or pytest configured in its `pyproject.toml`.

One command found in several places is one candidate.

**Propose**, in three parts, each with its own summary row, proposed and confirmed on its own, so the user can take one without the other:

- **Page**: when `page --check` prints `missing:`, the home's page from [seeds/project-page.md](seeds/project-page.md), with its placeholders filled from the home's facts, which `page --print` prints in full.
  It is in step when `page --check` prints `in step:`.
- **README link**: every page's link in the README's `## Pages` list, the page the **Page** part proposes included.
  `readme --print` prints the README as the write would leave it: with no README, the new file from [seeds/registry-readme.md](seeds/registry-readme.md), shown in full; otherwise shown as its diff, `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --print | diff -u projects/README.md -`.
  It is in step when `readme --check` prints `in step`, or only `no page:` lines.
- **Check**: each page's missing `check` key, the home's page first, then the others in name order, one question per page.
  It is in step when every readable page sets `check`: an existing `check` is never rewritten, whatever its value.
  Its one summary row takes its state from all the pages as step 3 says, and its Notes name each page that is not in step.
  The draft is `check: <command>` for one candidate, naming where it was found, or `check: none` for no candidate; show it as the page's diff.
  When a candidate looks wrong, such as one that checks nothing, say so beside the draft.
  With several candidates there is no draft: which one is the check command is the user's call, so the page's `check` is a finding with its candidates and stays unset; ask nothing about it, and list it in the end report under **Left for you** with the candidates.

Each of these is a finding, with no write proposed, listed in the end report under **Left for you**; the summary names it in the row of the part it concerns, a `no page:` link in **README link**'s, the last two in **Check**'s, and the rest in **Page**'s:

- an `unreadable:` page, naming what is wrong with it;
- a readable page that `differs from GitHub`, naming the key and GitHub's answer, or one whose repo `gh repo view` can't reach;
- a **taken page name**: `page --check` prints `taken:`, a page of that name that names another folder; the user renames one of the two projects;
- a `no page:` link, to a page that doesn't exist;
- a page whose `check` has several candidates, naming them;
- a page whose `path` is no checkout's root, so its candidates can't be read: the folder moved or isn't cloned here.

An existing page is never rewritten, whatever its state: the page is the user's once written, and **Check** only adds a `check` line to a page that sets none.
The section is in step when all three parts are and it has no finding.

**Write** each confirmed part, the page first:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme
```

`readme` links only the pages that exist, so a declined page gets no link.
Then add each confirmed `check: <command>` line by hand, just before the closing `---` of a page that exists, keeping every other line; skip a page that doesn't exist, such as a declined home's page.
A `check` is one line, and never empty, `true` or `false`.

Done when the README exists, a readable page names the root, every page has its link and sets `check` or has its several candidates recorded for the end report, or the user declined what is missing, and every finding is recorded for the end report.
