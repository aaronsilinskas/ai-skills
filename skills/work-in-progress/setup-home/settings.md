# Settings

`.claude/settings.json` holds two parts of this skill's, **Folder access** and the **git stash deny rule**.

The file is a finding of the section, with no edit for either part, when it is not a JSON object, or its `permissions` is not an object, or `permissions.deny` or `permissions.additionalDirectories` is not a list.
An absent file or key is no finding: the part that needs it adds it.

An edit adds or removes only its part's entries, as a text edit that leaves valid JSON, so every other line keeps its layout; a missing key goes at the end of its object.
An absent file's draft is a new JSON object with a two-space indent.

## Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each readable page but the home's.
Write each entry as an absolute path: its page's `path` with a leading `~` expanded to the user's home folder.
Claude Code's settings docs show no `~` form for this key, so an entry written from `~` may open nothing, with no message.
An entry that is the **Same folder** as a registered folder holds it, in whatever form it is written.

- A registered folder no entry holds: propose appending it.
- An entry written from `~` for a registered folder: propose rewriting it as absolute.
- An **extra** entry, naming no registered folder (the root included), or not a string: propose removing each as its own option beside **Keep them**, since the user may have added it on purpose.

Done when the list holds every registered folder and nothing else, or the user declined what differs, or the file is a finding.

## git stash deny rule

Every worktree of a repo shares one stash, so a bare `git stash pop` in one session can take another session's work.
The rule is two entries in `permissions.deny`, each that exact string: `"Bash(git stash*)"` and `"Bash(git -C * stash*)"`.
Propose appending each missing one after the entries already there.

Done when `permissions.deny` holds both entries, or the user declined the part, or the file is a finding.
