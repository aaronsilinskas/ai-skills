# Commit through a PR, and skill installs

Read this when `pending.sh` printed a `pending:` line other than `pending: none`, or an `untracked install:` line.
Its lines are typed: `pending: <file>` for each uncommitted or untracked **setup file** (the files this skill writes, and the output of `/setup-matt-pocock-skills`: its `## Agent skills` block and its `docs/agents/` files), a `branch:` line, and `untracked install: <path>` lines.

## Commit through a PR

This part shows whenever any setup file is pending, so on a run that wrote nothing too, such as a rerun after a full run that was never committed.

Suggest committing them on a branch and merging through a PR, so the change is reviewed, with one code block the user can copy that runs from the new branch to the open PR:

- name every `pending:` file in `git add`, in place of a placeholder;
- keep the `git switch -c` line when the `branch:` line says `keep the git switch`, and leave it out when it says `leave out the git switch`, which it does on a branch other than the repo's default one.

When the list holds files of `/setup-matt-pocock-skills`, such as an untracked `docs/agents/issue-tracker.md`, the block stages them too: say so, and say why, which is that they belong to the home, since every session started in it reads them.

For example, after a first run that wrote the registry and the labels doc, in a home where that skill's docs are untracked too:

```sh
git switch -c setup-home
git add -- projects/README.md projects/<page name>.md docs/agents/workflow-labels.md docs/agents/issue-tracker.md docs/agents/domain.md
git commit -m "Set up the home"
git push -u origin HEAD
gh pr create --fill
```

In add mode, the branch and message name the project, such as `git switch -c register-<page name>` and `git commit -m "Register <page name>"`.
The block stages every pending setup file there too, not only the project's page, the README and the settings file: say so, and say why, which is that the home's setup is committed as one change, and a setup file left out stays pending and comes back in the next run's commit block.

## Skill installs

This part shows only on a run that wrote the home, and only when `pending.sh` printed an `untracked install:` line.
Say what each choice means and leave it to the user:

- committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
- leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
  When this skill is installed in the home's `.claude/skills/`, ignoring that folder keeps this skill's own copy out of the home too, so each clone installs it before running `/setup-home`.
