# Commit through a PR, and skill installs

Read this when `pending.sh` printed anything other than `pending: none` alone.
Its lines are typed: `pending: <file>` for each uncommitted or untracked **setup file** (the files this skill writes, and the output of `/setup-matt-pocock-skills`: its `## Agent skills` block and its `docs/agents/` files), `pending, with /setup-matt-pocock-skills output: <file>` in its place for a file that skill wrote or added its block to, a `branch:` line, and `untracked install: <path>` lines.

## Commit through a PR

This part shows whenever any setup file is pending, on a run that wrote nothing too.

Suggest committing them on a branch and merging through a PR, so the change is reviewed, with one code block the user can copy that runs from the new branch to the open PR:

- name every pending file, of both kinds of `pending` line, in `git add`, in place of a placeholder;
- keep the `git switch -c` line when the `branch:` line says `keep the git switch`, and leave it out when it says `leave out the git switch`, which it does on a branch other than the repo's default one;
- fill in the home's absolute path for `<root>` and its GitHub `owner/repo` for `<owner/repo>`, so an agent can run each line too, in the form the leak-check hook allows.

When any line is `pending, with /setup-matt-pocock-skills output:`, the block stages that output too: say so, naming those files, and say why, which is that they belong to the home, since every session started in it reads them.

For example, after a first run that wrote the registry and the labels doc, in a home where that skill's docs are untracked too:

```sh
git -C <root> switch -c setup-home
git -C <root> add -- projects/README.md projects/<page name>.md docs/agents/workflow-labels.md docs/agents/issue-tracker.md docs/agents/domain.md
git -C <root> commit -m "Set up the home"
git -C <root> push -u origin setup-home
gh pr create -R <owner/repo> --title "Set up the home" --body "Set up the home with /setup-home."
```

In add mode, the branch, message and PR title name the project, such as `register-<page name>` and `Register <page name>`.
When the block also stages setup files beyond that project's page, `projects/README.md` and `.claude/settings.json`, name both, such as `setup-home` and `Set up the home and register <page name>`.
The block stages every pending setup file there too, not only the project's page, the README and the settings file: say so, and say why, which is that the home's setup is committed as one change, and a setup file left out stays pending and comes back in the next run's commit block.

## Skill installs

This part shows only on a run that wrote the home, and only when `pending.sh` printed an `untracked install:` line.
Say what each choice means and leave it to the user:

- committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
- leaving them out keeps the skills installed per machine, so each clone installs its own and they don't show in the home's history; adding them to `.gitignore` keeps `git status` clean.
  When this skill is installed in the home's `.claude/skills/`, ignoring that folder keeps this skill's own copy out of the home too, so each clone installs it before running `/setup-home`.
