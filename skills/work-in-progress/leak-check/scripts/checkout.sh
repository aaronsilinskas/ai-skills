#!/bin/sh
# The leak check on a checkout's tracked files, before a push the hook did not see:
# a project's main checkout or one of its linked worktrees, default the current one.
#
# Usage: sh checkout.sh [<checkout>]
# Exits 0 when nothing leaks or the project is private (it says which),
# 1 with each finding's file, line, rule and fix, and 2 on a usage error.
# Needs Python 3.11 or later as python3.

exec python3 -I "$(dirname "$0")/leak_check.py" checkout "$@"
