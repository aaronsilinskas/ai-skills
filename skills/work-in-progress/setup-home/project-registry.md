# Project registry

The registry is `projects/README.md`, which links every page under `## Pages`, and one page per project, `projects/<page name>.md`, the home's own included.

**The page format.**
A page's first line is `---`, then a **frontmatter** block of `key: value` lines, then a closing `---`, then a `# <page name>` heading and free notes.
This skill writes the keys [seeds/registry-readme.md](seeds/registry-readme.md) defines: `path`, `github` and `public`, in that order.

A page is **readable** when every frontmatter line is `key: value` (blank and `#` lines aside), the closing `---` is there, and it sets `path` absolute or from `~`, `github` as `owner/repo`, and `public` as `true` or `false`; a value's matching quotes don't count.
Other tools add keys of their own; this skill reads only its three.
The **page name** is the repo part of the project's origin `owner/repo`.
A project's **facts** are the values its page would hold: `path` as a **Home path**, `github` as GitHub's own `nameWithOwner`, and `public` as whether its `visibility` is `PUBLIC`, read with the **Origin URL** pipeline and `gh repo view <owner/repo> --json nameWithOwner,visibility`.
The home's `path` is its **main checkout**, so the **home's page** is the readable page whose `path` is the **Same folder** as that.
A **taken page name** is a `projects/<page name>.md` that exists but is unreadable or names another folder: the user renames one of the two projects.

## Read

1. Class each page, `projects/*.md` but `README.md`, as readable or not, naming what is wrong with an unreadable one.
2. For each readable page, test that its `path` is a checkout's root, and compare its `github` (ignoring letter case) and `public` with `gh repo view <github> --json nameWithOwner,visibility`.
3. Read the home's facts, and find the home's page.
4. Read `projects/README.md`: which pages its `## Pages` list links, as `- [<name>](<name>.md)`, and which links name no page.

## Propose

- **Page**: when there is no home's page, propose [seeds/project-page.md](seeds/project-page.md) filled from the home's facts, as `projects/<page name>.md`.
- **README link**: every page's link in the README's `## Pages` list, the proposed page's included.
  With no README, the draft is [seeds/registry-readme.md](seeds/registry-readme.md) with its `- [<name>](<name>.md)` line replaced by the links.
  Otherwise insert each missing link among the list's links in name order, ignoring letter case, or after them; with no `## Pages` heading, add the section at the end.

Each of these is a finding with no write, listed under **Left for you**; the summary names a link to a missing page in **README link**'s row, and the rest in **Page**'s:

- an unreadable page, naming what is wrong;
- a readable page that differs from GitHub, naming the key and GitHub's answer, or whose repo `gh repo view` can't reach;
- a taken page name;
- a link to a page that doesn't exist;
- a page whose `path` is no checkout's root, such as a folder that moved or isn't cloned here.

An existing page is the user's once written: never rewrite it.

## Write

Write the page first, then the README, linking only pages that exist, so a declined page gets no link.

Done when each part is in step, written, declined, or a recorded finding.
