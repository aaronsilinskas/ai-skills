# Settings

`.claude/settings.json` holds two parts of this skill's, **Folder access** and the **git stash deny rule**, each proposed and confirmed on its own.

The file is a finding of the section, with no edit for either part, when it is not a JSON object, or its `permissions` is not an object, or `permissions.deny` or `permissions.additionalDirectories` is not a list.
An absent file or key is no finding: the part that needs it adds it.

An edit adds or removes only its part's entries in a copy of the file, keeping every other key, entry, its order and the file's indent, and leaves valid JSON.
An absent file's draft is a new JSON object with a two-space indent.
With both parts confirmed, the second part's draft edits the first's.

## Folder access

`permissions.additionalDirectories` opens each registered project's folder to sessions started in the home, so it holds exactly the **registered folders**: the `path` of each readable page but the home's, and of a page this run proposes.
On a new home, or one whose only page is its own, that set is empty.
An entry that is the **Same folder** as a registered folder holds it, in whatever form it is written.

- A registered folder no entry holds: propose appending it, written as its page's `path`.
- An **extra** entry, naming no registered folder, the root included: propose removing each as its own option, since the user may have added it on purpose.
  A question holds up to three removals beside a **Keep them** option; ask the rest in further questions of the same batch.

Done when the list holds every registered folder and nothing else, or the user declined what differs, or the file is a finding.

## git stash deny rule

Every worktree of a repo shares one stash, so a bare `git stash pop` in one session can take another session's work.
The rule is two entries in `permissions.deny`, each that exact string: `"Bash(git stash*)"` and `"Bash(git -C * stash*)"`.
Propose appending each missing one after the entries already there.

Done when `permissions.deny` holds both entries, or the user declined the part, or the file is a finding.
