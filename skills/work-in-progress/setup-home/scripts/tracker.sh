#!/bin/sh
# Classes the issue tracker that /setup-matt-pocock-skills recorded in
# docs/agents/issue-tracker.md, in the current directory, the home's root, or
# in <folder>, a registered project's folder, a leading ~ expanded.
# Prints "GitHub Issues" when the file has the shape of that skill's GitHub
# template, its first line that isn't blank the heading
# "# Issue tracker: GitHub"; prints "other" otherwise, the file absent too.
# A doc for another tracker that only mentions `gh issue` is "other".
# With <folder>, prints "no folder" when <folder> is not a directory.
#
# Usage: sh tracker.sh [<folder>]

. "$(dirname "$0")/lib.sh"

if [ $# -gt 1 ]; then
  echo "usage: sh tracker.sh [<folder>]" >&2
  exit 2
fi
file=docs/agents/issue-tracker.md
if [ $# -eq 1 ]; then
  dir=$(expand_tilde "$1")
  if [ ! -d "$dir" ]; then
    echo "no folder"
    exit 0
  fi
  file=$dir/$file
fi
if [ -f "$file" ] && awk '
  /^[[:space:]]*$/ { next }
  { found = ($0 ~ /^# Issue tracker: GitHub[[:space:]]*$/); exit }
  END { exit !found }' "$file"; then
  echo "GitHub Issues"
else
  echo other
fi
