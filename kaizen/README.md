# kaizen

Run coding agents across several repositories, some public and some private, and two things go wrong.
The agents do the mechanical steps a little differently each time, such as branching a ticket's work from the wrong place.
And details of the private repositories, such as their names, local file paths or links to their notes, slip into a public repository's commits, pull requests and issues.

kaizen is a command-line tool that does those steps the same way every time, so the agents only make the judgement calls.
Before a public repository's commit, pull request or issue goes out, kaizen checks its text and refuses to send it if it would expose a private repository; this is the leak check.
kaizen also gives each ticket its own git worktree, opens the pull request, and publishes specs and issues.

kaizen needs only the Python standard library at runtime.

## The home repository

Most people start by running skills inside a single repository.
Once you work across many, keeping the skills and configuration in sync gets hard, and each repository gives the agent a slightly different setup.
A home repository is the next step: one repository that holds your skills, agent instructions and configuration, where your agent sessions start, and from which they work across the project repositories it lists, so agents behave the same in all your projects.
kaizen builds on [The Home Repo Pattern](https://www.aihero.dev/the-home-repo-pattern), which defines a Home Repo as "one repository that holds your skills, your AGENTS.md and your shared docs" that you run your agent in (some call it a meta-repo).
On top of that, kaizen gives a home:

- a list of the project repositories it works on, which kaizen's commands read;
- shared workflow instructions, rendered from kaizen's templates and refreshed with each release, so every home and session stays in step;
- the leak check above, keeping private repositories' details out of public ones;
- the same commands for the mechanical steps, every time.

## Quick start

Install it from PyPI:

```sh
uv tool install kaizen-kit
```

That puts two commands on your path, `kaizen` and its short alias `kz`.
They are the same program; docs and hooks spell out `kaizen`.

Then, in the git repo you want as your home (one with a GitHub `origin`), preview what setting it up would do:

```sh
kaizen home init --dry-run
```

It prints its checks and every file it would write in full, such as the list of repositories, the workflow instructions and `kaizen.toml`, and writes nothing.
Run it again without `--dry-run` to make the home; it ends with a checklist of the steps only you can do, such as registering your projects.

Register each project the home works on from its main checkout with `kaizen project add <name>`.
It detects what it can, such as the GitHub repo from `origin`, asks for the rest when run in a terminal, and has a flag for every field, so an agent can run it without prompts.

## The workflow skill

`kaizen-workflows` is a sidecar skill: it carries a home's rules for running Matt Pocock's workflow skills (`to-spec`, `to-tickets`, `implement`, `implement-spec`, `triage` and `to-idea`) without editing them.
It is work in progress, still being vetted, and its rules may change.
`npx skills add aaronsilinskas/ai-skills` leaves it out, so install it by URL from the home's root:

```sh
npx skills add https://github.com/aaronsilinskas/ai-skills/tree/main/kaizen/skills/kaizen-workflows
```

`npx skills update` updates it from the same URL.

## The setup skills

Two skills set up a home, each in one guided run that writes only what you confirm, and each audits an existing home the same way.
Run `/setup-home` first: it makes the repo a home, with its list of projects, and needs no kaizen.
Then run `/setup-kaizen`, which layers kaizen onto that home: `kaizen.toml`, the hook entries, the leak check and the rest.

`setup-home` comes with `npx skills add aaronsilinskas/ai-skills`, and runs after `/setup-matt-pocock-skills`.
`setup-kaizen` is work in progress too, and that install leaves it out, so install it by URL from the home's root:

```sh
npx skills add https://github.com/aaronsilinskas/ai-skills/tree/main/kaizen/skills/setup-kaizen
```

## Upgrade

Install without a version pin.
`uv tool upgrade` leaves an install made with `kaizen-kit==X.Y.Z` at that version, printing "Nothing to upgrade".
To move to the latest release, pinned or not, run `uv tool install kaizen-kit@latest`.

On this release, run `kaizen home sync` once in each home to bring its workflow instructions (the synced files) up to date with the templates.
This release is the final sync: later releases leave a home's synced files as they are.
A home records the release that last synced it as its synced version, in `kaizen.toml`.
Every command refuses an install older than that until you run `uv tool install kaizen-kit@latest`.

## Use

Commands are grouped noun then verb:

```sh
kaizen ticket start <project> <issue>
kaizen spec status <spec>
kaizen project leak-check
```

`kaizen --help` lists the groups, and `kaizen <group> --help` lists each group's commands.
Every command that changes anything checks its preconditions first and has a `--dry-run`.
Every run ends its stderr with `kaizen: exit <code>`, whichever name you invoked it by, so `kaizen ... 2>&1 | tail` always keeps the outcome.

Run kaizen inside a home (the tree under a directory holding `kaizen.toml`), or from one of its projects' roots with `KAIZEN_HOME` set to the home's root.

### Specs and tickets

`kaizen spec start <N>` pushes a spec's integration branch, `spec-<N>`, to `origin` at once.

`kaizen ticket start <project> <issue> --spec <N>` warns about each open blocker not yet integrated into `spec-<N>`, naming it, and starts the ticket anyway.
`kaizen spec status <N>` leaves such a ticket off its frontier.

`kaizen ticket diff <worktree> --base` prints the commit to review a ticket from: the merge base of its base branch and `HEAD`, a SHA that stays put while other tickets integrate.

### A home's CI

A home's CI runs `uvx --refresh-package kaizen-kit --from kaizen-kit==<synced version> kaizen home sync --check`, which fails on a hand edit to a synced file.
It also validates the home marker and every registry page, so a malformed page fails CI rather than the next command that reads it.
`--refresh-package` makes uv ask PyPI again, since a CI cache's package list may predate a release made minutes earlier.

Even so, PyPI's CDN can serve a stale index for a few minutes after a release, and uv then reports no version of kaizen-kit at the synced version.
So a home's CI can run the check in this bash loop, which retries that one resolution failure, 3 attempts 30 seconds apart, and fails at once on any other error, such as a hand edit the check finds:

```bash
for attempt in 1 2 3; do
  out=$(uvx --refresh-package kaizen-kit --from kaizen-kit==<synced version> kaizen home sync --check 2>&1) && { printf '%s\n' "$out"; break; }
  status=$?; printf '%s\n' "$out" >&2
  [[ $out == *"no version of kaizen-kit"* && $attempt -lt 3 ]] || exit "$status"
  echo "PyPI index not ready yet, retrying in 30s" >&2; sleep 30
done
```

### Hooks

The `kaizen hook` commands are pre-commit hooks; a home's `docs/agents/pre-commit-hooks.md` lists the `.pre-commit-config.yaml` entries that run them.

## Contributing

To develop or release kaizen, read [CONTRIBUTING.md](https://github.com/aaronsilinskas/ai-skills/blob/main/CONTRIBUTING.md#kaizen).
