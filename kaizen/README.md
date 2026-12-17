# kaizen

Run coding agents across several repositories, some public and some private, and two things go wrong.
The agents do the mechanical steps a little differently each time, such as branching a ticket's work from the wrong place.
And details of the private repositories, such as their names, local file paths or links to their notes, slip into a public repository's commits, pull requests and issues.

kaizen is a command-line tool that does those steps the same way every time, so the agents only make the judgement calls.
Before a public repository's commit, pull request or issue goes out, kaizen checks its text and refuses to send it if it would expose a private repository; this is the leak check.
kaizen also gives each ticket its own git worktree, opens the pull request, and publishes specs and issues.

kaizen needs only the Python standard library at runtime.

The skills in this repo don't use kaizen's workflow commands: the `ticket`, `spec`, `issue`, `pr` and `project` groups.
[#369](https://github.com/aaronsilinskas/ai-skills/issues/369) removes them.
The `pocock-sidecar` skill holds the ticket and spec workflow, the `leak-check` skill the leak check, and the `auto-merge` skill the choice of which pull requests merge themselves.
kaizen's [hooks](#hooks) stay until then, so a home that runs them keeps kaizen installed.

## The home repository

Most people start by running skills inside a single repository.
Once you work across many, keeping the skills and configuration in sync gets hard, and each repository gives the agent a slightly different setup.
A home repository is the next step: one repository that holds your skills, agent instructions and configuration, where your agent sessions start, and from which they work across the project repositories it lists, so agents behave the same in all your projects.
kaizen builds on [The Home Repo Pattern](https://www.aihero.dev/the-home-repo-pattern), which defines a Home Repo as "one repository that holds your skills, your AGENTS.md and your shared docs" that you run your agent in (some call it a meta-repo).
On top of that, a home has:

- a list of the project repositories it works on, which `setup-home` keeps;
- shared workflow rules, in the `pocock-sidecar` skill, so every home and session follows the same steps;
- the leak check above, in the `leak-check` skill, keeping private repositories' details out of public ones.

## Quick start

Install it from PyPI:

```sh
uv tool install kaizen-kit
```

That puts two commands on your path, `kaizen` and its short alias `kz`.
They are the same program; docs and hooks spell out `kaizen`.

Then set up the git repo you want as your home (one with a GitHub `origin`) as the next section says.

Register each project the home works on with `/setup-home add <path>`.

## Set up a home

Run `/setup-home` in the repo first: it makes the repo a home, with its list of projects, and needs no kaizen.
`setup-home` comes with `npx skills add aaronsilinskas/ai-skills`, and runs after `/setup-matt-pocock-skills`.

Then add a `kaizen.toml` at the home's root, which makes the repo a home for kaizen.
Its `[leak]` table lists, under `own`, the text the leak check keeps out of public projects: the home's own GitHub repo and its local path.

```toml
[leak]
own = ["<owner>/<repo>", "<home path>"]
allow = []
```

## Upgrade

Install without a version pin.
`uv tool upgrade` leaves an install made with `kaizen-kit==X.Y.Z` at that version, printing "Nothing to upgrade".
To move to the latest release, pinned or not, run `uv tool install kaizen-kit@latest`.

A home records the release that last synced it as its synced version, in `kaizen.toml`.
Every command refuses an install older than that until you run `uv tool install kaizen-kit@latest`.

## Use

Commands are grouped noun then verb, such as `kaizen hook leak-check`.
`kaizen --help` lists the groups, and `kaizen <group> --help` lists each group's commands.
`kaizen --help` also lists the workflow groups, which no skill uses and [#369](https://github.com/aaronsilinskas/ai-skills/issues/369) removes.
Every command that changes anything checks its preconditions first and has a `--dry-run`.
Every run ends its stderr with `kaizen: exit <code>`, whichever name you invoked it by, so `kaizen ... 2>&1 | tail` always keeps the outcome.

Run kaizen inside a home (the tree under a directory holding `kaizen.toml`), or from one of its projects' roots with `KAIZEN_HOME` set to the home's root.

### Hooks

The `kaizen hook` commands are pre-commit hooks.
To run them, add these entries to the `.pre-commit-config.yaml` of the home or project:

```yaml
repos:
  - repo: local
    hooks:
      - id: kaizen-leak-check
        name: kaizen leak check
        entry: kaizen hook leak-check
        language: system
        pass_filenames: false
      - id: kaizen-no-commit-to-branch
        name: kaizen no commit to branch
        entry: kaizen hook no-commit-to-branch
        language: system
        pass_filenames: false
        always_run: true
      - id: kaizen-prose-marks
        name: kaizen prose marks
        entry: kaizen hook prose-marks
        language: system
      - id: kaizen-section-banners
        name: kaizen section banners
        entry: kaizen hook section-banners
        language: system
      - id: kaizen-work-tracking
        name: kaizen work-tracking references
        entry: kaizen hook work-tracking
        language: system
```

When the `leak-check` skill's install step runs in a repo, it replaces the `kaizen-leak-check` entry there with its own hook.

## Contributing

To develop or release kaizen, read [CONTRIBUTING.md](https://github.com/aaronsilinskas/ai-skills/blob/main/CONTRIBUTING.md#kaizen).
