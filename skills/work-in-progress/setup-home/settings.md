# Settings

`.claude/settings.json` holds two parts of this skill's, **Folder access** and the **git stash deny rule**, each proposed and confirmed on its own.
`scripts/settings.sh` makes every read and edit of the file, with `python3`.
First read the file's shape:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" shape
```

- `absent` or `ok`: go on to the parts.
  An absent `permissions`, `deny` or `additionalDirectories` is no finding: the part that needs it adds it.
- `finding:` and what is wrong, such as a file that is not a JSON object: a finding of the section; propose no edit for either part, and list it under **Left for you** with the fix by hand.

Each part's read prints `ok` when the part is in step, or one line per entry that is missing or extra.
An edit run with `--print` before its command writes the edited file to stdout and leaves the file alone, so the proposal is that output's diff against the file, such as `sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" --print add-deny <entry>... | diff -u .claude/settings.json -`, or, with the file absent, the new file's whole content.
An edit changes only its part's entries, keeping every other key and entry in order, and writes the whole file back as JSON, one entry per line, so a hand-formatted file comes out reformatted; the `--print` diff shows that before the user confirms.
With both parts confirmed, write them in the order below, the second editing the file the first left.

## Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each `readable:` line of `registry.sh pages` except the home's page, and of a page this run proposes.
On a new home, or one whose only page is its own, that set is empty.

Pass each registered folder as its page's `path`, quoted so the shell keeps its `~`, or none when the set is empty:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" dirs "<path>" ...
```

Folders compare with a leading `~` expanded and a trailing `/` dropped, so an entry naming a registered folder in another form matches and stays as it is.

- `missing: <folder>`: propose appending it, written as its page's `path` is.
- `extra: <entry>`: an entry naming no registered folder, the home's root included.
  Propose removing each as its own option, since the user may have added it on purpose and keep it.
  The question tool takes at most four options, so a question holds up to three removals beside a **Keep them** option; with more than three `extra:` entries, ask the rest in further questions of the same batch.

The edits, one value per folder or entry the user confirmed:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" add-dir "<path>"
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" remove-dir "<entry>"
```

`remove-dir` takes the entry exactly as the read printed it.

Done when the list holds every registered folder and nothing else, or the user declined what differs, or the file's shape is a finding.

## git stash deny rule

Every worktree of a repo shares one stash, so a bare `git stash pop` in one session can take another session's work.
The rule is two entries in `permissions.deny`, each that exact string: `"Bash(git stash*)"` and `"Bash(git -C * stash*)"`.
This read prints `missing: <entry>` for each one absent:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/settings.sh" deny 'Bash(git stash*)' 'Bash(git -C * stash*)'
```

Propose appending each missing entry after the entries already there.
The edit is the same command with `add-deny` in place of `deny`, passing every missing entry in that one call.

Done when `permissions.deny` holds both entries, or the user declined the part, or the file's shape is a finding.
