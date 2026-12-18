# Home rules

The home rules are a `## Home` section, from [seeds/home-rules.md](seeds/home-rules.md), telling an agent in the home where it is, which project a request targets, and where that project's facts live.
The section is this skill's, kept equal to the seed, so the seed's opening line tells the user a home's own rules go in a section of their own.

Two parts, each with its own row and question: the **`## Home` section** and the **CLAUDE.md import**.

## `## Home` section

**The section** runs from its `## Home` line to the line before the next `## ` heading, or to the file's end. It is in step when, its trailing blank lines aside, it equals the seed.

**The file.** One file at the root holds the section; this part never creates the other:

- Only `AGENTS.md`, or only `CLAUDE.md`: that file.
- Both, and `CLAUDE.md` holds only `@AGENTS.md` lines: `AGENTS.md`.
- Both with their own content, and exactly one holds an in-step section: that one.
- Both with their own content otherwise: ask the user which file, leading with the one holding a `## Home` line when exactly one does, else the one holding the `## Agent skills` line; the summary row says the file is the user's to choose.

**Propose:**

- With no `## Home` line: the seed as a new section just before the `## Agent skills` line, with one blank line after it, or at the file's end after one blank line.
- With a section that differs: the seed in its place, keeping the blank lines that end it. A user who wants their changes kept moves them to a section of their own, which this skill leaves alone.

## CLAUDE.md import

Claude Code loads `CLAUDE.md` and never `AGENTS.md` on its own, so a Claude session gets `AGENTS.md` only when `CLAUDE.md` imports it with a line `@AGENTS.md` (or `@./AGENTS.md`).
The part is in step when `AGENTS.md` is absent or the import is there.
Otherwise propose:

- with no `CLAUDE.md`: create it holding the one line `@AGENTS.md`;
- with a `CLAUDE.md`: add `@AGENTS.md` and one blank line above its content.

Done when the `## Home` section equals the seed and the import is in place or not needed, or the user declined what differs.
