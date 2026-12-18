# writing-for-agents: sidecar notes

The prose-marks commit hook, beside Matt's `writing-for-agents` skill.
It enforces plain marks in Markdown, which Matt's skill leaves out.
A commit fails on each line of a Markdown file (`.md` or `.markdown`) that holds an em dash or a curly quote, and names the file, line and mark.
En dashes pass, for ranges.
The hook is [scripts/prose_marks.py](scripts/prose_marks.py), which runs alone with `python3` and the standard library.

## Install the hook

To install it in a repo:

1. Copy `scripts/prose_marks.py` into the repo, keeping its name, to `scripts/hooks/` unless the repo's docs name another folder for hook scripts.
2. Add this hook to the `hooks:` list of the `repo: local` entry in the repo's `.pre-commit-config.yaml`, adding that entry only if there is none, with the copy's path in `entry`:

   ```yaml
   - repo: local
     hooks:
       # ...the entry's existing hooks stay...
       - id: prose-marks
         name: prose-marks
         entry: python3 scripts/hooks/prose_marks.py
         language: system
   ```

3. Remove kaizen's prose-marks entry, the one whose `entry` is `kaizen hook prose-marks`, if the file has one.

The install is done when the config holds the prose-marks entry and no kaizen entry for it.
