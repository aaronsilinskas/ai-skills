#!/bin/sh
# The leak-check skill's install step, in a repo or in a home.
#
# Usage: sh install.sh repo|home check|diff|write [<root>]
# <root> defaults to the root of the git checkout the script runs in.
#
# repo: copies leak_check.py, staged.sh, checkout.sh and text.sh into the
# repo's .leak-check/ folder, and adds the local pre-commit hook entry that
# runs the copied staged.sh, in place of kaizen's leak-check entry when the
# config holds one.
# home: creates leak-check.toml from the [leak] table of kaizen.toml, and adds
# env.LEAK_CHECK_HOME to .claude/settings.json beside KAIZEN_HOME. It never
# edits kaizen.toml or KAIZEN_HOME.
#
# check prints one line per part a write would change or that needs the user,
# or `in step`, and exits 0 only when it printed `in step`. diff prints what
# write would change. write makes those changes and prints `written: <file>`
# for each, or `in step`. Exits 2 on a usage error.
# Needs Python 3.11 or later as python3.

exec python3 -I "$(dirname "$0")/install.py" "$@"
