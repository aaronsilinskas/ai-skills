## Home

`/setup-home` keeps this section equal to its seed, so put this home's own rules in a section of their own.

- **Start here.** Agent sessions start in this home.
  Its projects, this home included, are listed in `projects/`, one page each; register another with `/setup-home add` and the project's folder.
- **Target project.** Before any work, settle which project the request targets: this home or another project in `projects/`.
  Ask if the request doesn't make it clear.
- **Project facts.** For a project other than this home, read its `AGENTS.md` (or `CLAUDE.md`) and every doc it points to, each in full, before acting.
  Its issue tracker, labels, domain docs, coding standards and test command come from there, never from this home's docs.
  When a skill says "the issue tracker docs" or "the domain docs", it means the project's.
- **File access only.** Each project's folder is open to sessions here through `permissions.additionalDirectories` in `.claude/settings.json`, which grants file access only.
  No project instruction file or skill loads with it, which is why the rule above says to read them.
- **Commands.** Run `git`, `gh`, the tracker's CLI and the project's scripts inside the project: `git -C` with the path on its page, `gh -R` with its `github` repo, or `cd` into its folder first.
- **Public projects.** When a project's page says `public: true`, nothing committed there may name this home, its paths or its other projects.
- **Other homes.** This home never names or describes another home, in what it commits or in git-ignored files.
