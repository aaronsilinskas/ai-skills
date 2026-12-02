# Prerequisite skills

The skill sets a home needs before `setup-kaizen` runs its sections, one row per set.
A set is present when its marker skill is: one skill that ships only with that set and is visible to the session wherever the set is installed.
Add a row for each set your home's docs name, with its marker skill and how to install the whole set.
The command is one way to install it; a home may install its skills another way.

| Set | Marker skill | Install |
| --- | --- | --- |
| Matt Pocock's skills, `mattpocock/skills` | `setup-matt-pocock-skills` | The current command for this agent from his [install docs](https://github.com/mattpocock/skills#installation-30-second-setup), read at run time |
| The engineering skills, `aaronsilinskas/ai-skills` | `to-idea` | `npx skills add https://github.com/aaronsilinskas/ai-skills/tree/main/skills/engineering --skill '*'` |
| `kaizen-workflows`, `aaronsilinskas/ai-skills` | `kaizen-workflows` | `npx skills add https://github.com/aaronsilinskas/ai-skills/tree/main/kaizen/skills/kaizen-workflows` |
