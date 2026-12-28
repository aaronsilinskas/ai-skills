# Report what is missing

List every missing prerequisite in one message, one row per distinct fix, in this table's order, then stop the run.

| Prerequisite | Fix |
| --- | --- |
| The `aaronsilinskas/ai-skills` skills | `npx skills@latest add aaronsilinskas/ai-skills --skill '*'`, in a code block the user can copy |
| The output of `/setup-matt-pocock-skills` | One row naming each missing file and the block: the user runs `/setup-matt-pocock-skills`, one of the `aaronsilinskas/ai-skills` skills |
| `gh` signed in | `gh auth login` |
| A GitHub `origin` | Add or fix the `origin` remote |
| `gh` reaching the origin repo | `gh auth login` with an account that can read the repo |

## Close

End with an ask that names each fix, such as "Install the `aaronsilinskas/ai-skills` skills, then run `/setup-matt-pocock-skills`", and tell the user to run this skill again once the fixes are in.
Run no section and write nothing.
