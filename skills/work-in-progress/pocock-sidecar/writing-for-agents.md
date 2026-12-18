# writing-for-agents: sidecar notes

The prose-marks commit hook, beside Matt's `writing-for-agents` skill.
It enforces the plain-marks convention of the repo these skills come from, which Matt's skill leaves out.
A commit fails on each line of a Markdown file (`.md` or `.markdown`) that holds an em dash or a curly quote, and names the file, line and mark.
En dashes pass, for ranges.
The hook is [scripts/prose_marks.py](scripts/prose_marks.py), which runs alone with `python3` and the standard library.

## Install the hook

To install it in a repo:

1. Copy `scripts/prose_marks.py` into the repo, keeping its name, to `scripts/hooks/` unless the repo names another folder.
2. Add a local entry to the repo's `.pre-commit-config.yaml` that runs the copy:

   ```yaml
   - repo: local
     hooks:
       - id: prose-marks
         name: prose-marks
         entry: python3 scripts/hooks/prose_marks.py
         language: system
   ```

3. Remove kaizen's prose-marks entry, the one whose `entry` is `kaizen hook prose-marks`, if the file has one.
