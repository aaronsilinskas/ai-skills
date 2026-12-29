# Contributing

How to change this repo's skills (`skills/`) and plugins (`plugins/`), and check the change.

## Setup

Install the commit hooks once per clone with `uvx pre-commit install`; they need only `python3` on your PATH.
[.pre-commit-config.yaml](.pre-commit-config.yaml) lists them.
The hook scripts in `scripts/hooks/` are copies of the skills' own, since a repo runs a skill's hook from its own copy, as each skill's install steps say.
CI runs `scripts/check.sh` on every pull request, which fails when a copy differs from its skill's script.

## Conventions

Skills follow [Matt's authoring conventions](https://github.com/mattpocock/skills/blob/main/AGENTS.md), the [agentskills.io specification](https://agentskills.io/specification) and its [best practices](https://agentskills.io/skill-creation/best-practices):

- No em-dashes. Rewrite each sentence by hand rather than substituting a character.
- An operative cross-skill call says `Call the Skill tool with "x"` (or `Call the Skill tool twice, for "x" and "y"`).
- A user-invoked skill may call model-invoked skills, never another user-invoked one. In that case it tells the user to run `/x`.
- Quote any `description:` that contains `: `.
- A skill's directory takes its frontmatter `name:`.
- Every skill ships `agents/openai.yaml` in Matt's shape. User-invoked skills set `policy.allow_implicit_invocation: false`.
- Spell it "subagent", without a dash.
- A skill copied from someone else keeps its credit: their license, unmodified, as `LICENSE.txt` in the skill's folder, a `license:` line in the frontmatter, and `author` and `source` under `metadata`. A second source gets a `CREDITS.md`, as in `pr`.
- Write a skill as instructions an agent carries out with judgement. Keep a script only where it must run with no agent present, such as a commit hook's body, or where its logic is too fiddly to state in prose.

One exception to Matt's conventions: skill frontmatter keeps `argument-hint` wherever a skill has one, so the slash-command prompt still hints at what to pass.

Use the `writing-for-agents` skill when creating or updating a skill.

### Changing existing skill text

Change what a skill already says only to add behavior the maintainer asked for, or to fix a **named defect**: a wrong result the text causes, with the situation in which an agent gets it wrong.

- **Look for the defect in past runs, issues and PRs** before you change the text. When it rests on reading alone, say so in the PR.
- **Repetition, length and style are not defects**, and neither are different words for the same idea. For existing text, this comes before the pruning advice in `writing-for-agents`.
- **Keep the original wording** where a new one would only say the same thing.
- **Treat a cut to a template, or to a list of what to include, as a risk:** less detail there gives less detail in the output.


## Plugins

Each plugin's icon is `plugins/<plugin>/.claude-plugin/icon.png`, rendered from `icon.svg` beside it; the validator and the plugin directory read the PNG.
To change it, edit `icon.svg`, re-render it as `icon.png`, a square PNG of 512 to 2048 px, and bump the plugin's version in both its `plugin.json` and `.claude-plugin/marketplace.json`.

Each plugin's `tsconfig.json` extends `.claude-plugin/types/tsconfig.json`, which Claude Code writes when it loads the plugin in an interactive `--plugin-dir` session ([Get type definitions for your version](https://code.claude.com/docs/en/plugins/mods/create.md)).
A fresh clone has no such folder, so type-checking fails until you start that session once from the repo's root:

```bash
claude --plugin-dir plugins/<plugin>
```

Then `tsc -p plugins/<plugin>` and your editor type-check the plugin against the Claude Code version that wrote the types; start the session again after you update Claude Code.
A `claude -p` session does not write the folder.
Never commit it: the `.gitignore` that Claude Code writes inside it ignores the whole folder.
`scripts/check.sh` doesn't need it: `claude plugin test` passes without it.

## Consistency check

Before a PR, and after adding, removing or editing a skill, run the check command:

```bash
bash scripts/check.sh
```

It runs every check even after a failure, prints a PASS, FAIL or SKIP line for each, and exits non-zero if anything failed.
It works from any directory.

The script's header comment is the list of what it checks, and each failure names the file, line and fix.
The plugin checks need the `claude` CLI on the PATH and report SKIP without it; CI installs it.

CI (`.github/workflows/check.yml`) runs the same command on every pull request and on pushes to `main`.

### Skill tests

A skill's tests live in its own folder, in `skills/<bucket>/<skill>/tests/`, as `test_*.py` files.
They use Python's standard-library `unittest`, so they need no package and no install.
A test drives the skill's script as a whole, through its arguments, exit code, output and the files it leaves, and finds the script from its own path, not from the working directory.

The check command finds each skill's `tests/` folder and runs `python3 -B -m unittest discover` on it, with one PASS or FAIL line per skill.
A skill with no `tests/` folder passes unchanged, but a `tests/` folder that runs no test fails on Python 3.12 or later.
To run one skill's tests alone:

```bash
python3 -B -m unittest discover -s skills/<bucket>/<skill>/tests
```

## Upstream

The skills copied from [Matt Pocock's](https://github.com/mattpocock/skills) are this repo's own, and are edited here.
[`UPSTREAM.md`](UPSTREAM.md) records the commit they were last compared with, and how to pull in a later fix by hand.
