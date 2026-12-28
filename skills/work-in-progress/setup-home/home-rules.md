# Home rules

The home rules are the `## Home` section, kept equal to [seeds/home-rules.md](seeds/home-rules.md).

## `## Home` section

**The section** runs from the first **`## Home` line** to the line before the next `## ` heading, or to the file's end. It is in step when, its trailing blank lines aside, it equals the seed.

**The file.** Put the section in `AGENTS.md` when `CLAUDE.md` only imports it or is a symlink to it, else in the one file there.
When both hold their own content, use the one holding an in-step section; with none, ask in this part's question, leading with the one holding a `## Home` line, else the `## Agent skills` line.
This part never creates the other file.

**Propose:**

- With no `## Home` line: the seed as a new section just before the `## Agent skills` line, with one blank line after it, or at the file's end after one blank line.
- With a section that differs: the seed in its place, keeping the blank lines that end it. A user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

## CLAUDE.md import

Claude Code skips `AGENTS.md` when a `CLAUDE.md` or `CLAUDE.local.md` is there, and older versions never read it, so `CLAUDE.md` imports it: the **import** is a line `@AGENTS.md` or `@./AGENTS.md`, whitespace aside.
The part is in step when `AGENTS.md` is absent, the import is there, or `CLAUDE.md` is a symlink to `AGENTS.md`.
Otherwise propose:

- with no `CLAUDE.md`: create it holding the one line `@AGENTS.md`;
- with a `CLAUDE.md`: add `@AGENTS.md` and one blank line above its content.

Done when the `## Home` section equals the seed and the import is in place or not needed, or the user declined what differs.
