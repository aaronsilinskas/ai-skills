# Install the leak check

The check installs only into a home, where it runs as a Claude Code hook with no skill loaded.
No project repo gets a copy of the scripts or a commit hook: a project's commits, pushes and posts are checked by the hook of the home the session starts in.
Rerun the install to keep the home in step.
Show the user every change as a diff, and write only what they confirm.
When nothing differs, report "in step" and write nothing.

## In a home

From the home's root:

1. Create `leak-check.toml` with a `[leak]` table, as **The home** in [SKILL.md](SKILL.md) shows.
   With no `kaizen.toml`, draft `own` from the home's `<owner>/<repo>` and its path written from `~`, and confirm both with the user.
2. Set `env.LEAK_CHECK_HOME` in `.claude/settings.json` to the home's main checkout, written from `~`, so a script run by hand from a project's checkout finds the home.
3. Add the hook to `hooks.PreToolUse` in `.claude/settings.json`, with `<skill>` the path of this skill's folder in the home, from the home's root, such as `.claude/skills/leak-check`:

   ```json
   {
     "matcher": "Bash",
     "hooks": [
       {
         "type": "command",
         "command": "python3 -I \"$CLAUDE_PROJECT_DIR/<skill>/scripts/hook.py\" || exit 2",
         "timeout": 60,
         "onFailure": "block"
       }
     ]
   }
   ```

   The hook runs the scripts from the skill's folder, so updating the home's copy of the skill updates the check.
   `onFailure: "block"` blocks the command when the hook fails or reaches its `timeout`, in seconds; without it, a hook that times out lets the command run.
   It needs Claude Code v2.1.295 or later, and `|| exit 2` blocks the command on an older one when `python3` can't start.
   An older Claude Code still lets the command run when the hook times out.

4. Add one line to the home's `AGENTS.md` that points agents at the **Rule for agents** in this skill's `SKILL.md`, so they write guarded commands in the form the hook allows; point to it, rather than copy it, so it can't drift.

After the write, the session must restart in the home to load the hook and the variable.

Transitional, until kaizen's hooks are gone: when the home has a `kaizen.toml`, copy its `[leak]` table into `leak-check.toml`, and set `LEAK_CHECK_HOME` beside `KAIZEN_HOME`.
Leave `kaizen.toml` and `KAIZEN_HOME` as they are, since kaizen's hooks still read them.
When `leak-check.toml` already exists and its `[leak]` table differs from `kaizen.toml`'s, tell the user, and let them choose which to keep.
