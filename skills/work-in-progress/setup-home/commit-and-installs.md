# Commit through a PR, and skill installs

A **setup file** is a file this skill writes, or the output of `/setup-matt-pocock-skills`: anything under `projects/` or `docs/agents/`, `.claude/settings.json`, `.gitignore`, `AGENTS.md` and `CLAUDE.md`.
It is **pending** when `git status --porcelain --untracked-files=all` lists it.

## Commit through a PR

This part shows whenever a setup file is pending, on a run that wrote nothing too.
Suggest committing every pending setup file on a branch and merging through a PR, so the change is reviewed, in one code block the user or an agent can copy, with `<root>` and `<owner/repo>` filled in:

```sh
git -C <root> switch -c setup-home
git -C <root> add -- projects/README.md projects/<page name>.md docs/agents/workflow-labels.md
git -C <root> commit -m "Set up the home"
git -C <root> push -u origin setup-home
gh pr create -R <owner/repo> --title "Set up the home" --body "Set up the home with /setup-home."
```

Leave out the `git switch -c` line when HEAD is on a branch other than the default (`gh repo view --json defaultBranchRef`, else `origin/HEAD`), which already holds the work.
When the block stages the output of `/setup-matt-pocock-skills`, name those files and say they belong to the home, since every session started in it reads them.

## Skill installs

This part shows only on a run that wrote a setup file, and only when `git ls-files --others --exclude-standard --directory -- .agents .claude/skills skills-lock.json` lists an untracked install.
Say what each choice means and leave it to the user:

- committing them vendors the skills into the home, so every clone gets the same copies and each update arrives as a diff reviewed in a PR;
- leaving them out keeps the skills installed per machine, so each clone installs its own; adding them to `.gitignore` keeps `git status` clean.
