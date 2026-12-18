# Report what is missing

List every missing prerequisite in one message, one row per distinct fix, in this table's order, then stop the run.

| Prerequisite | Fix |
| --- | --- |
| Each skill set on [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md) | The whole set's install from that list, in a code block the user can copy; one row per set |
| The output of `/setup-matt-pocock-skills` | One row naming each missing file and the block: the user runs `/setup-matt-pocock-skills`, which ships with Matt Pocock's skills, so his set's row comes first when it is missing too |
| `gh` signed in | `gh auth login` |
| A GitHub `origin` | Add or fix the `origin` remote |
| `gh` reaching the origin repo | `gh auth login` with an account that can read the repo |

## Matt Pocock's skills

His set's row shows the project-scope install from the seed list, `npx skills@latest add mattpocock/skills --skill '*'`, with the link to his install docs.
Its `--skill '*'` takes every skill in the set with no picker, so the marker skill comes with them.

Read the **Installation** section of his README at run time, from its `## Installation` heading to the next `## ` heading:

```sh
gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw'
```

- When it gives a different project-scope command, show that one in its place.
- When the read fails, or the README has no such section, show the seed's command and link.
- A command that differs from the seed's only by flags is the same command, so show the seed's: a flag the README marks optional, such as `-a <agent>`, or the seed's `--skill '*'`, which only skips the picker.
- A plugin install lands at user scope, in every repo the user opens, so when his README recommends one, name it after the command only as the user-scope alternative, and say to pick one of the two: installing both installs every skill twice.

## Close

End with an ask that names each missing set, such as "Install Matt Pocock's skills and the engineering skills, then run `/setup-matt-pocock-skills`", and tell the user to run this skill again once the fixes are in.
Run no section and write nothing.
