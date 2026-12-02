# Projects

This folder is the home's project registry, `projects/` beside its `kaizen.toml`.
Each project the home's sessions work on, the home itself included, has one page here, `<name>.md`, and `<name>` is the name `kaizen` commands take for it.
A page starts with a frontmatter block of `key: value` lines between two `---` lines, which `kaizen` reads; the rest of the page is free notes.
The project's own repo holds its facts and docs, and its page only points at them.
`kaizen project add` writes a project's page and links it under **Pages**.
`kaizen project add --help` explains each key a page sets.

## Pages

- [<repo>](<repo>.md)
