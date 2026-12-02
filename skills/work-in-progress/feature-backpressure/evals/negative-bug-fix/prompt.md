---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Fix the bug where `filekit export` lists its own output file in the index when you run it twice.

Input files: README.md, filekit/__init__.py, filekit/cli.py, filekit/export.py, filekit/sync.py, filekit/transport.py, filekit/upload.py, tests/test_sync.py, web/settings.html, web/style.css
