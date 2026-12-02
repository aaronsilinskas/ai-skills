# Projects

This folder is the home's project registry, `projects/` beside its `kaizen.toml`.
Each project the home's sessions work on, the home itself included, has one page here,
`<name>.md`, and `<name>` is the name `kaizen` commands take for it.
A page starts with a frontmatter block of `key: value` lines between two `---` lines, which `kaizen`
reads; the rest of the page is free notes. The project's own repo holds its facts and docs, and
its page only points at them. `kaizen project add` writes a project's page and lists it below.

## Keys

- `path` (required): the project's main checkout, absolute or from `~`. Every command that takes a
  project name or runs from a project's root finds the project by it, and the leak check lets the
  home's projects mention it.
- `github` (required): the project's GitHub repo, `owner/repo`. The `kaizen ticket`, `kaizen spec`,
  `kaizen issue` and `kaizen pr` commands run `gh` against it, and the leak check lets the home's
  projects mention it and treats its owner as one of the home's owners.
- `public` (required): `true` or `false`, whether the repo is public. The leak check, which
  `kaizen ticket ship`, the `kaizen spec` commands, the publish commands and
  `kaizen project leak-check` run, keeps the home's own repo and path (`leak.own` in `kaizen.toml`)
  out of a public project.
- `check` (optional, but `kaizen spec integrate` refuses a project without it): the project's check
  command, a shell command, or the literal `none` for a project with nothing to run. It runs from
  the root of a fresh worktree, so it installs what it needs itself. `kaizen spec integrate` runs it
  before pushing a spec's integration branch.
- `code_paths` (optional, but a docs change is refused without it): comma-separated paths a docs
  change may not touch. An entry ending in `/` covers everything under that directory, and any other
  names one file. An entry holding `*` or `?` is a glob, matched against the whole path from the
  project root: `*` and `?` never cross `/` but do match a leading `.`, `**` as a whole segment
  matches any number of directories, and a glob ending in `/` covers everything under each directory
  it matches. Brackets are literal. `kaizen ticket start` and `kaizen ticket ship` check a docs
  change against it.
- `worktree_root` (optional): where the project's ticket worktrees go, absolute or from `~`; default
  `<path>/.claude/worktrees`. `kaizen ticket start` puts them there, the commands that take a ticket
  worktree find its project by it, and the leak check lets the home's projects mention it.
- `auto_merge_paths` (optional): comma-separated paths, as in `code_paths`, that a docs change's PR
  may auto-merge for. `kaizen ticket ship` enables auto-merge on a docs change's PR when every path
  it changes is under one of them.
- `worktree_links` (optional): comma-separated git-ignored paths relative to the project root, such
  as a downloaded tool, with no globs. `kaizen ticket start` symlinks each one from the main
  checkout into the worktrees it makes.

## Pages

- [<repo>](<repo>.md)
