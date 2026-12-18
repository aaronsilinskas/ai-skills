# Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes three keys on a new page, in this order, and then a fourth, `check`:

- `path`: the project's checkout root, as a **Home path**.
- `github`: the project's repo as `owner/repo`, GitHub's own `nameWithOwner`.
- `public`: `true` when that repo's visibility is `PUBLIC`, `false` otherwise.
- `check`: the project's check command, run from its checkout's root, or `none` when it has nothing to run.

A page is **readable** when it has the closing `---` and sets `path`, `github` and `public`, with `path` absolute or from `~`, `github` as `owner/repo`, and `public` as `true` or `false`; a value's matching quotes don't count.
Other tools add keys of their own; this skill reads only its four.
The **page name** is the repo part of the project's origin `owner/repo`.
A project's **facts** are the values its page would hold: read them with the **Origin URL** pipeline and `gh repo view <owner/repo> --json nameWithOwner,visibility`.
The **home's page** is the readable page whose `path` is the **Same folder** as the root.

## Read

1. Class each page, `projects/*.md` but `README.md`, as readable or not, naming what is wrong with an unreadable one.
2. For each readable page, compare its `github` (ignoring letter case) and `public` with `gh repo view <github> --json nameWithOwner,visibility`.
3. Read the home's facts, and find the home's page.
4. Read `projects/README.md`: which pages its `## Pages` list links, as `- [<name>](<name>.md)`, and which links name no page.
5. For each readable page that sets no `check`, and the home's page when **Page** proposes it, find the **check candidates** in its checkout, which you only read: the commands that test, lint or type-check the whole repo from its root, found in `scripts/check.sh` (as `bash scripts/check.sh`), the `run:` steps of `.github/workflows/`, the root's `package.json` scripts, `Makefile` or `justfile` targets, or pytest configured in its `pyproject.toml` (as `uv run pytest` when the root has a `uv.lock`, else `pytest`). One command found in several places is one candidate.

## Propose

Each part has its own summary row and question:

- **Page**: when there is no home's page, propose [seeds/project-page.md](seeds/project-page.md) filled from the home's facts, as `projects/<page name>.md`.
- **README link**: every page's link in the README's `## Pages` list, the proposed page's included.
  With no README, the draft is [seeds/registry-readme.md](seeds/registry-readme.md) with its `- [<name>](<name>.md)` line replaced by the links.
  Otherwise insert each missing link among the list's links in name order, ignoring letter case, or after them; with no `## Pages` heading, add the section at the end.
- **Check**: each page's missing `check` key, the home's page first, then the others in name order, one question per page.
  The draft is `check: <command>` for one candidate, naming where it was found, or `check: none` for none, shown as the page's diff.
  When a candidate looks wrong, such as one that checks nothing, say so beside the draft.
  With several candidates, offer each as an option, naming where it was found, and `none`.
  The part is in step when every readable page sets `check`, whatever its value.

Each of these is a finding with no write, listed under **Left for you**; the summary names a `no page` link in **README link**'s row, a page whose checkout can't be read in **Check**'s, and the rest in **Page**'s:

- an unreadable page, naming what is wrong;
- a readable page that differs from GitHub, naming the key and GitHub's answer, or whose repo `gh repo view` can't reach;
- a **taken page name**: `projects/<page name>.md` exists but names another folder, or is unreadable; the user renames one of the two projects;
- a link to a page that doesn't exist;
- a page whose `path` is no checkout's root, such as a folder that moved or isn't cloned here.

An existing page is the user's once written: never rewrite it, and add only a `check` line to a page that sets none.

## Write

Write the page first, then the README, linking only pages that exist, so a declined page gets no link.
Then add each confirmed `check: <command>` line just before the closing `---` of a page that exists.
A `check` is one line, and never empty, `true` or `false`.

Done when the README exists, a readable page names the root, every page has its link and sets `check`, or the user declined what is missing, and every finding is recorded.
