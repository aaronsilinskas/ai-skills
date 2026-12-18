# `.gitignore`

Agent worktrees live in `.claude/worktrees/`, and ignoring that folder keeps them out of `git status`.
A line ignores it when, its whitespace and its leading and trailing `/` stripped, it is `.claude/worktrees`.
The proposal appends `.claude/worktrees/` on its own line, after a newline when the file lacks a final one, or creates `.gitignore` holding it.

Done when `.gitignore` holds a line that ignores `.claude/worktrees`, or the user declined the section.
