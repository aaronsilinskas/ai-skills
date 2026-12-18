# Commit through a PR, and skill installs

A **setup file** is a file this skill writes, or the output of `/setup-matt-pocock-skills`: anything under `projects/` or `docs/agents/`, `.claude/settings.json`, `.gitignore`, `AGENTS.md` and `CLAUDE.md`.
It is **pending** when `git status --porcelain --untracked-files=all` lists it.

## Commit through a PR

This part shows whenever a setup file is pending, on a run that wrote nothing too.

Suggest committing them on a branch and merging through a PR, so the change is reviewed, with one code block the user can copy that runs from the new branch to the open PR:

- name every pending setup file in `git add`;
- keep the `git switch -c` line on the default branch (`gh repo view --json defaultBranchRef`, else `origin/HEAD`), on a detached HEAD, or when neither names one; leave it out on any other branch, which already holds the work;
- fill in the root's absolute path for `<root>` and its `owner/repo`, so an agent can run each line too.

When the block stages the output of `/setup-matt-pocock-skills` (`docs/agents/issue-tracker.md`, `triage-labels.md`, `domain.md`, or a `## Agent skills` block that HEAD's copy lacks), say so, naming those files, and say they belong to the home, since every session started in it reads them.

For example, after a first run:

```sh
git -C <root> switch -c setup-home
git -C <root> add -- projects/README.md projects/<page name>.md docs/agents/workflow-labels.md docs/agents/issue-tracker.md docs/agents/domain.md
git -C <root> commit -m "Set up the home"
git -C <root> push -u origin setup-home
gh pr create -R <owner/repo> --title "Set up the home" --body "Set up the home with /setup-home."
```

In add mode, the branch, message and PR title name the project, such as `register-<page name>` and `Register <page name>`.
When the block also stages setup files beyond that project's page, the README and the settings file, name both, such as `Set up the home and register <page name>`, and say why: the home's setup is committed as one change, and a file left out comes back in the next run's block.

## Skill installs

This part shows only on a run that wrote a setup file, and only when `git ls-files --others --exclude-standard --directory -- .agents .claude/skills skills-lock.json` lists an untracked install.
Say what each choice means and leave it to the user:

- committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
- leaving them out keeps the skills installed per machine, so each clone installs its own; adding them to `.gitignore` keeps `git status` clean.
  When this skill is installed in the home's `.claude/skills/`, ignoring that folder keeps this skill's own copy out of the home too, so each clone installs it before running `/setup-home`.
