# Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys, in this order:

- `path`: the project's folder, its checkout root, in the form of the home path.
- `github`: the project's GitHub repo as `owner/repo`, GitHub's own answer from `gh repo view`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.

Other tools add keys of their own as more lines in the same block; this skill reads only its three, so a page with extra keys is in step while those three are.
A page is **readable** when it follows this format, which `scripts/lib.sh`'s `parse_page` checks.
The **page name** is the repo part of the `owner/repo` the project's `origin` names.

`scripts/registry.sh` makes every read, preview and write of this section.

**Read**, in calls of this section's own:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" pages
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page --check
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --check
```

`pages` classes each page as `readable:` or `unreadable:`, marks the **home's page**, the readable page whose `path` names the root, and gives GitHub's answer for each readable one.

**Propose**, in two parts, each with its own summary row, proposed and confirmed on its own, so the user can take one without the other:

- **Page**: when `page --check` prints `missing:`, the home's page from [seeds/project-page.md](seeds/project-page.md), with its placeholders filled from the home's facts, which `page --print` prints in full.
  It is in step when `page --check` prints `in step:`.
- **README link**: every page's link in the README's `## Pages` list, the page the **Page** part proposes included.
  `readme --print` prints the README as the write would leave it: with no README, the new file from [seeds/registry-readme.md](seeds/registry-readme.md), shown in full; otherwise shown as its diff, `sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme --print | diff -u projects/README.md -`.
  It is in step when `readme --check` prints `in step`, or only `no page:` lines.

Each of these is a finding, with no write proposed, listed in the end report under **Left for you**; the summary names it in the row of the part it concerns, a `no page:` link in **README link**'s and the rest in **Page**'s:

- an `unreadable:` page, naming what is wrong with it;
- a readable page that `differs from GitHub`, naming the key and GitHub's answer, or one whose repo `gh repo view` can't reach;
- a **taken page name**: `page --check` prints `taken:`, a page of that name that names another folder; the user renames one of the two projects;
- a `no page:` link, to a page that doesn't exist.

An existing page is never rewritten, whatever its state: the page is the user's once written.
The section is in step when both parts are and it has no finding.

**Write** each confirmed part, the page first:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" page
sh "${CLAUDE_SKILL_DIR}/scripts/registry.sh" readme
```

`readme` links only the pages that exist, so a declined page gets no link.

Done when the README exists, a readable page names the root and every page has its link, or the user declined what is missing, and every finding is recorded for the end report.
