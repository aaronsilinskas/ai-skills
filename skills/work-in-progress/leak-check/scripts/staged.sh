#!/bin/sh
# The leak check on the index of the checkout it runs in: the pre-commit hook's
# mode. File names pre-commit passes are ignored; the whole index is checked.
#
# Usage: sh staged.sh [<file>...]
# Exits 0 when nothing leaks or the project is private (it says which),
# 1 with each finding's file, line, rule and fix, and 2 on a usage error.
# Needs Python 3.11 or later as python3.

exec python3 -I "$(dirname "$0")/leak_check.py" staged "$@"
