# Commit hooks

This skill carries three pre-commit hooks:

- `section-banners` and `work-tracking` refuse banner and work-tracking comments. Both run [`scripts/comment_hooks.py`](scripts/comment_hooks.py) (its docstring gives each rule) with `python3` alone.
- `prose-marks` refuses em dashes and curly quotes in Markdown, and passes en dashes. pre-commit's `pygrep` runs it from the config alone.

## Install

For each hook the user wants, in the repo:

1. For a script hook, copy its script to `scripts/hooks/`, unless the repo's docs name another folder for hook scripts.
2. Add its entry below to the `hooks:` list of the `repo: local` item in `.pre-commit-config.yaml`, adding that item if there is none. For a script hook, put the copy's path in `entry`.
3. Exclude the paths that hold vendored or third-party text, with an `exclude:` on the entry or at the config's top level.
4. If the clone has no pre-commit Git hook yet, run `pre-commit install` from its main checkout. Without it, the entries run only by hand.

```yaml
- id: section-banners
  name: section banners
  entry: python3 scripts/hooks/comment_hooks.py section-banners
  language: system
- id: work-tracking
  name: work-tracking references
  entry: python3 scripts/hooks/comment_hooks.py work-tracking
  language: system
- id: prose-marks
  name: prose-marks (use - and straight quotes)
  language: pygrep
  entry: "\u2014|\u2018|\u2019|\u201c|\u201d"
  types: [markdown]
```

Copy the `prose-marks` entry exactly. Its double quotes let YAML decode the escapes, where single quotes crash the hook. Its `|` alternation matches whole characters, where a `[...]` class matches single UTF-8 bytes and hits the en dash.

The install is done when the clone has the Git hook and each new entry passes `pre-commit run <id> --all-files`, or the user has seen its hits.

When this skill updates, copy each script again: the repo runs its own copy.
