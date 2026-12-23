# Report what is missing

List every missing prerequisite in one message, one row per distinct fix, in this table's order, then stop the run.

| Prerequisite | Marker | Fix |
| --- | --- | --- |
| Matt Pocock's skills | `setup-matt-pocock-skills` | `npx skills@latest add mattpocock/skills --skill '*'`, the whole set at project scope, from his [install docs](https://github.com/mattpocock/skills#installation-30-second-setup), in a code block the user can copy |
| The engineering skills | `to-idea` | `npx skills@latest add aaronsilinskas/ai-skills --skill '*'`, in a code block the user can copy |
| The output of `/setup-matt-pocock-skills` | | One row naming each missing file and the block: the user runs `/setup-matt-pocock-skills`, which ships with Matt Pocock's skills |
| `gh` signed in | | `gh auth login` |
| A GitHub `origin` | | Add or fix the `origin` remote |
| `gh` reaching the origin repo | | `gh auth login` with an account that can read the repo |

## Matt Pocock's skills

Show the command and link above; if the **Installation** section of his README (`gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw'`) gives a different project-scope command, show that.
A command that differs only by flags, such as `-a <agent>`, is the same command; when the read fails, show the one above.
When his README recommends a plugin, name it only as the user-scope option: pick one, never both, since both install every skill twice.

## Close

End with an ask that names each missing set, such as "Install Matt Pocock's skills and the engineering skills, then run `/setup-matt-pocock-skills`", and tell the user to run this skill again once the fixes are in.
Run no section and write nothing.
