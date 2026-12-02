# Prerequisite skills

The skill sets a home needs before `setup-home` runs its sections, one row per set.
A set is present when its marker skill is: one skill that ships only with that set and is visible to the session wherever the set is installed.
Add a row for each set your home's docs name, with its marker skill and how to install the whole set.
The install is one way to get the set; a home may install its skills another way.

| Set | Marker skill | Install |
| --- | --- | --- |
| Matt Pocock's skills, `mattpocock/skills` | `setup-matt-pocock-skills` | `npx skills@latest add mattpocock/skills --skill '*'`, the whole set at project scope, from his [install docs](https://github.com/mattpocock/skills#installation-30-second-setup); his Claude Code plugin install is the user-scope alternative |
| The engineering skills, `aaronsilinskas/ai-skills` | `to-idea` | `npx skills add https://github.com/aaronsilinskas/ai-skills/tree/main/skills/engineering --skill '*'` |
