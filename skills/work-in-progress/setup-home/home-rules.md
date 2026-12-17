# Home rules

The home rules are a `## Home` section, from [seeds/home-rules.md](seeds/home-rules.md), telling an agent in the home where it is, which project a request targets, where that project's facts live, and that the home never names or describes another home.
The section is this skill's, kept equal to the seed, so the seed's opening line tells the user a home's own rules go in a section of their own.

Two parts, each with its own summary row, proposed and confirmed on its own: the **`## Home` section** and the **CLAUDE.md import**.

**Read**, in calls of this section's own.
First the layout, one line per file: `<file>: absent`, or `<file>: present`, followed by `, holds ## Home` when it has a `## Home` line and, for `CLAUDE.md`, `, only imports AGENTS.md` when it does; a flag left out does not hold:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/rules-layout.sh"
```

From it, pick the section's file as **`## Home` section** says, then run both parts' checks, `home-rules.sh --check <file>` and `claude-import.sh --check`; when both files hold their own content, run `home-rules.sh --check` on each, which settles the file or shows each one's state in the question.
When both parts print `in step`, the read is done.
Otherwise, or when the file is the user's to choose, read each present file whole from disk with `cat`, and the seed, so the question can show them.

## `## Home` section

**The file.** One file at the root holds the section; this part never creates the other:

- Only `AGENTS.md`, or only `CLAUDE.md`: that file.
- Both, and `CLAUDE.md` only imports `AGENTS.md`: `AGENTS.md`.
- Both, each with its own content, and exactly one holds a `## Home` section that `home-rules.sh --check` prints `in step` for: that one, so a rerun after the section's write asks nothing.
- Both, each with its own content, otherwise: ask the user which file, leading with the one holding a `## Home` line when exactly one does, and otherwise the one holding the `## Agent skills` block; the summary row says the file is the user's to choose.

**The section** runs from its `## Home` line to the line before the next `## ` heading, or to the file's end, its trailing blank lines aside.
This prints its state, `absent`, `in step` or `differs`, so the comparison with the seed is the script's:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" --check <AGENTS.md or CLAUDE.md>
```

- `absent`: propose the seed as a new section just before the `## Agent skills` line, or at the file's end when it has none.
- `differs`: propose the seed in its place; a user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

Either proposal's diff is `sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" --print <file> | diff -u <file> -`.
After confirmation, the write splices the seed in as it is, keeping every other line of the file; pass it the chosen file:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/home-rules.sh" <AGENTS.md or CLAUDE.md>
```

## CLAUDE.md import

Claude Code loads `CLAUDE.md` and never `AGENTS.md` on its own, so in a home with `AGENTS.md` a Claude session gets the home rules and the `## Agent skills` block only when `CLAUDE.md` imports `AGENTS.md`, with a line `@AGENTS.md`.
The part is in step when `AGENTS.md` is absent or the import is there.
Otherwise propose it:

- `AGENTS.md` and no `CLAUDE.md`: create `CLAUDE.md` holding the one line `@AGENTS.md`, shown as the new file.
- Both, with no import in `CLAUDE.md`: add `@AGENTS.md` and one blank line above its content, shown as the diff.

`scripts/claude-import.sh` reads, previews and writes it: `--check` prints `in step` or `missing`, and the proposal is `sh "${CLAUDE_SKILL_DIR}/scripts/claude-import.sh" --print | diff -u CLAUDE.md -`, or that output alone as the new file when `CLAUDE.md` is absent.
After confirmation, write it:

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/claude-import.sh"
```

Done when the `## Home` section equals the seed and the import is in place or not needed, or the user declined what differs.
