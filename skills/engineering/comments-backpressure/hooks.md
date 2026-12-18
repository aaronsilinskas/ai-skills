# Commit hooks

[`scripts/comment_hooks.py`](scripts/comment_hooks.py) refuses two kinds of comment at commit time: `section-banners` and `work-tracking` (its docstring gives each rule).
It runs with `python3` and the standard library alone, so the repo holds its own copy and needs no package.

To install both hooks in a repo:

1. Copy the script into the repo as `scripts/hooks/comment_hooks.py`, unless the repo's docs name another folder for hook scripts.
2. Add these two hooks to the `hooks:` list of the `repo: local` entry in the repo's `.pre-commit-config.yaml`, adding that entry only if there is none, with the copy's path in each `entry`:

   ```yaml
   - repo: local
     hooks:
       # ...the entry's existing hooks stay...
       - id: section-banners
         name: section banners
         entry: python3 scripts/hooks/comment_hooks.py section-banners
         language: system
       - id: work-tracking
         name: work-tracking references
         entry: python3 scripts/hooks/comment_hooks.py work-tracking
         language: system
   ```

3. Remove any hook entry whose `entry` is `kaizen hook section-banners` or `kaizen hook work-tracking`; the new entries replace them.

The install is done when the config holds both new entries and no kaizen entry for either rule.
