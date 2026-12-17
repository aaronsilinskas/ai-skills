# Projects

This folder is the home's project registry.
Each project that sessions started in the home work on, the home itself included, has one page here, named after the repo part of its GitHub repo.
A page starts with a frontmatter block of `key: value` lines between two `---` lines:

- `path`: the project's folder, written from `~` when it is under the user directory;
- `github`: its GitHub repo, as `owner/repo`;
- `public`: `true` when that repo is public, `false` otherwise;
- `check`: the command that checks the project, run from its folder, or `none` when it has nothing to run; left unset, it means the check is not known yet.

Other tools may add keys of their own to the same block, such as the auto-merge skill's `code_paths`.
The rest of the page is free notes: the project's own repo holds its facts and docs, and its page only points at them.
Register a project with `/setup-home add` and its folder's path, which writes its page and links it under **Pages**.

## Pages

- [<name>](<name>.md)
