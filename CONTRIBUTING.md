# Contributing

How to change this repo's skills (`skills/`), plugins (`plugins/`) and kaizen (`kaizen/`), check the change, and release kaizen.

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
- Spell it "sub-agent".
- Write a skill as instructions an agent carries out with judgement. Keep a script only where it must run with no agent present, such as a commit hook's body, or where its logic is too fiddly to state in prose.

One exception to Matt's conventions: skill frontmatter keeps `argument-hint` wherever a skill has one, so the slash-command prompt still hints at what to pass.

Use Matt's `writing-for-agents` skill (installed under `.claude/skills/`) when creating or updating a skill.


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

[`UPSTREAM.md`](UPSTREAM.md) records the `mattpocock/skills` commit this overlay was last tested against, and how to sync to a newer one.

## kaizen

kaizen lives in `kaizen/`, with a `src` layout and its own `pyproject.toml` and lock file.
The skills don't use its workflow commands (`ticket`, `spec`, `issue`, `pr` and `project`), and [#369](https://github.com/aaronsilinskas/ai-skills/issues/369) removes them; their work is in `pocock-sidecar`, `leak-check` and `auto-merge`.
Its `hook` commands stay until then, for homes that still run them; this repo's commits run the copies in `scripts/hooks/`.
Its glossary, decisions and domain map start from [`GLOSSARY-MAP.md`](GLOSSARY-MAP.md).
Run everything through `uv` from `kaizen/`:

```sh
uv run kaizen --help
uv run pytest -q
bash scripts/check.sh
```

`kaizen/scripts/check.sh` runs every check kaizen's code must pass, and fails if any of them does; the script is the list.
The tests sit inside the package, beside the code they cover, and the built wheel leaves them out.

### Try an unreleased change

Install a local build from the repo's root:

```sh
uv tool install ./kaizen
```

kaizen's version comes from git: a build at a `kaizen-vX.Y.Z` tag is that release, and a build from any later commit is a dev version past it, such as `0.1.1.dev3+g<sha>`.

### Release

A tag `kaizen-vX.Y.Z` releases kaizen to PyPI as `kaizen-kit`, and nothing else does.
The release workflow, `.github/workflows/release.yml`, runs only on those tags.
It checks out the full history, so the build can read the tags, runs `kaizen/scripts/check.sh`, and builds a wheel and sdist with `uv build`.
The build works out the version from the tag, through `hatch-vcs`, so `kaizen/pyproject.toml` holds none.
The workflow refuses a wheel whose version is not the tag's without its `kaizen-v` prefix, then lists the wheel and refuses it if it holds any test file.
Its publish job takes the build from the first job and uploads it through PyPI's Trusted Publisher, from the protected `pypi` environment, so no PyPI token is stored anywhere.

To check a build by hand, from `kaizen/` with the tag checked out:

```sh
uv build --no-sources --out-dir dist
uv run python scripts/release_check.py version kaizen-vX.Y.Z dist/kaizen_kit-X.Y.Z-py3-none-any.whl
uv run python scripts/release_check.py wheel dist/kaizen_kit-X.Y.Z-py3-none-any.whl
```

To release:

1. Tag a commit on `main` `kaizen-vX.Y.Z` and push the tag.
2. Approve the `pypi` environment's deployment when the run asks.
3. Check the release by hand: `uvx --refresh --from kaizen-kit==X.Y.Z kaizen --help`.
   PyPI can take a few minutes to serve it.
