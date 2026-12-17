#!/bin/sh
# The leak check on text about to be posted to the GitHub repo of the project
# whose checkout it runs in: issue, PR or comment text, from files or stdin.
#
# Usage: sh text.sh [<file>...]   (no file, or -, reads stdin)
# Exits 0 when nothing leaks or the project is private (it says which),
# 1 with each finding's text (file name or stdin), line, rule and fix, and 2 on a usage error.
# Needs Python 3.11 or later as python3.

exec python3 -I "$(dirname "$0")/leak_check.py" text "$@"
