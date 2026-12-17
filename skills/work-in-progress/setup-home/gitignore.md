# `.gitignore`

Agent worktrees live in `.claude/worktrees/`, and ignoring that folder keeps them out of `git status`.
A line ignores it when, its whitespace and its leading and trailing `/` stripped, it is `.claude/worktrees`.
The proposal appends `.claude/worktrees/` on its own line, or creates `.gitignore` holding it.

`scripts/gitignore.sh` reads, previews and writes it: `--check` prints `in step` or `missing`, and the proposal is `sh "${CLAUDE_SKILL_DIR}/scripts/gitignore.sh" --print | diff -u .gitignore -`, or that output alone as the new file when `.gitignore` is absent.
After confirmation, write it:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/gitignore.sh"
```

Done when `.gitignore` holds a line that ignores `.claude/worktrees`, or the user declined the section.
