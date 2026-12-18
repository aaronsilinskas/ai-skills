# Install the leak check

Install the check where it runs with no skill loaded, and rerun the install to keep it current.
Show the user every change as a diff, and write only what they confirm.
When nothing differs, report "in step" and write nothing.

## In a public repo

From the repo's root:

1. Copy `leak_check.py`, `staged.sh`, `checkout.sh` and `text.sh` from this skill's `scripts/` into the repo's `.leak-check/`, replacing each copy that differs.
2. Add this hook to a `repo: local` item of `.pre-commit-config.yaml`:

   ```yaml
   - id: leak-check
     name: leak check
     entry: sh .leak-check/staged.sh
     language: system
     pass_filenames: false
     always_run: true
   ```

   `always_run` keeps the hook running when a top-level `exclude` filters out every staged file.

   Transitional, until kaizen's hooks are gone: when the config holds kaizen's `kaizen hook leak-check` entry, replace it, so one leak check runs per commit.

The copies and the entry name no home and no home path.
Then the user commits `.leak-check/` and the config, and runs `pre-commit install` in the main checkout when the hook is not yet installed.

## In a home

From the home's root:

1. Create `leak-check.toml` with a `[leak]` table, as **The home** in [SKILL.md](SKILL.md) shows.
   With no `kaizen.toml`, draft `own` from the home's `<owner>/<repo>` and its path written from `~`, and confirm both with the user.
2. Set `env.LEAK_CHECK_HOME` in `.claude/settings.json` to the home's main checkout, written from `~`.

After the write, the session must restart in the home to read the new variable.

Transitional, until kaizen's hooks are gone: when the home has a `kaizen.toml`, copy its `[leak]` table into `leak-check.toml`, and set `LEAK_CHECK_HOME` beside `KAIZEN_HOME`.
Leave `kaizen.toml` and `KAIZEN_HOME` as they are, since kaizen's hooks still read them.
When `leak-check.toml` already exists and its `[leak]` table differs from `kaizen.toml`'s, tell the user, and let them choose which to keep.
