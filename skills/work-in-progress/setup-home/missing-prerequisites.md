# Report what is missing

Read this when `prereqs.sh` printed anything other than `ok`.
List every missing prerequisite in one message, one row per distinct fix, in the order the script printed them, then stop the run.

| Prerequisite | The script's line | Fix |
| --- | --- | --- |
| Each skill set on the seed list | `missing skill set: <set> (no <marker>)` | The whole set's install from the seed list, [seeds/prerequisite-skills.md](seeds/prerequisite-skills.md), as a command in a code block the user can copy; one row per set |
| The output of `/setup-matt-pocock-skills`: a `## Agent skills` block in `AGENTS.md` or `CLAUDE.md`, and `docs/agents/issue-tracker.md` and `domain.md` | `missing, from /setup-matt-pocock-skills:` | One row naming each missing file and the block: the user runs `/setup-matt-pocock-skills`, which ships with Matt Pocock's skills, so when that set is missing too, its row comes first |
| `python3` (`settings.sh` and `labels.sh` read JSON with it, since no JSON tool ships with both macOS and Linux) | `missing: python3` | Install Python 3: on macOS, `xcode-select --install`, whose Command Line Tools also bring `git`; on Linux, the distribution's `python3` package |
| `gh` signed in | `missing: gh signed in` | `gh auth login` |
| A GitHub `origin` | `missing: an origin remote` or `missing: a GitHub origin` | Add or fix the `origin` remote |
| `gh` reaching the origin repo | `missing: gh can't reach the origin repo` | `gh auth login` with an account that can read the repo; the script skips this test while `gh` is signed out, so that one fix gets one row |

`triage-labels.md` is no prerequisite: `/setup-matt-pocock-skills` writes it only when the `triage` skill is installed.

## Matt Pocock's skills

His set's row, first when it is missing, shows the project-scope install from the seed list, `npx skills@latest add mattpocock/skills --skill '*'`, in a code block, with the link to his install docs.
Its `--skill '*'` takes every skill in the set with no picker, so the marker skill comes with them.

Read his README's **Installation** section at run time; this prints that section alone, or `not read:` and the reason:

```sh
sh "<this skill's folder>/scripts/install-docs.sh"
```

- When it gives a different project-scope command, show that one in its place.
- When it prints `not read:`, show the seed's command and link.
- A command that differs from the seed's only by flags is the same command, so show the seed's: a flag the README marks optional, such as `-a <agent>` with "omit -a to choose", or the seed's `--skill '*'`, which only skips the picker the README's command opens.
- A plugin install lands at user scope, in every repo the user opens, so when his README recommends one, name it after the command only as the user-scope alternative.
  Say to pick one of the two: installing both the plugin and the files installs every skill twice.

## Close

End with an ask that names each missing set, such as "Install Matt Pocock's skills and the engineering skills, then run `/setup-matt-pocock-skills`".
Tell the user to run this skill again once the fixes are in.
Then stop: run no section and write nothing.
