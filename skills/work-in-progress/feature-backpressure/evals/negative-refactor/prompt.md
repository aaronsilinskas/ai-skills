---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Refactor filekit/upload.py so the retry loop and its backoff live in one reusable helper, without changing behaviour.

Input files: README.md, filekit/__init__.py, filekit/cli.py, filekit/export.py, filekit/sync.py, filekit/transport.py, filekit/upload.py, tests/test_sync.py, web/settings.html, web/style.css
