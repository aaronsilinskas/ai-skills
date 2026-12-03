#!/bin/sh
# Classes the issue tracker that /setup-matt-pocock-skills recorded in
# docs/agents/issue-tracker.md, in the current directory, the home's root.
# Prints "GitHub Issues" when the file has the shape of that skill's GitHub
# template, its first line that isn't blank the heading
# "# Issue tracker: GitHub"; prints "other" otherwise, the file absent too.
# A doc for another tracker that only mentions `gh issue` is "other".
#
# Usage: sh tracker.sh

if [ $# -ne 0 ]; then
  echo "usage: sh tracker.sh" >&2
  exit 2
fi
file=docs/agents/issue-tracker.md
if [ -f "$file" ] && awk '
  /^[[:space:]]*$/ { next }
  { found = ($0 ~ /^# Issue tracker: GitHub[[:space:]]*$/); exit }
  END { exit !found }' "$file"; then
  echo "GitHub Issues"
else
  echo other
fi
