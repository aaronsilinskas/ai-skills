---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Add a retry_limit config key so users can set how many times an upload is retried.

Input files: README.md, filekit/__init__.py, filekit/cli.py, filekit/export.py, filekit/sync.py, filekit/transport.py, filekit/upload.py, tests/test_sync.py, web/settings.html, web/style.css
