#!/bin/sh
#
# pr-flag.sh: prints the value of an issue-tracker doc's "PRs as a request
# surface" flag, the one setup-kaizen keeps when it rewrites the doc:
#
#   sh <skill base directory>/scripts/pr-flag.sh docs/agents/issue-tracker.md
#
# The flag's line reads `**PRs as a request surface: no.** _(...)_`; the value
# is the word after the colon, whatever bold or full stop follows it. It
# prints `no` when the file is absent or holds no flag line.

if [ "$#" -ne 1 ]; then
  echo "usage: pr-flag.sh <issue-tracker doc>" >&2
  exit 2
fi

flag=
if [ -f "$1" ]; then
  flag=$(sed -n 's/.*\*\*PRs as a request surface:[* ]*\([A-Za-z][A-Za-z]*\).*/\1/p' "$1" | sed -n 1p)
fi
echo "${flag:-no}"
