#!/bin/sh
# Writes this skill's seeds/home-rules.md into <file> as its ## Home section,
# leaving every other line as it is:
#   - with a ## Home line, replaces that section, up to the next "## " heading
#     or the end, keeping the blank lines that end it;
#   - otherwise adds the seed just before the ## Agent skills line, with one
#     blank line after it, or at the end after one blank line when the file
#     has none.
# Prints what it did.
#
# With --check it changes nothing and prints the section's state: "absent"
# with no ## Home line, "in step" when the section, its trailing blank lines
# dropped, equals the seed, and "differs" otherwise.
#
# Usage: sh home-rules.sh [--check] <file>
# <file> is AGENTS.md or CLAUDE.md, relative to the current directory or absolute.

check=
[ "${1-}" = --check ] && { check=1; shift; }
if [ $# -ne 1 ] || [ ! -f "$1" ]; then
  echo "usage: sh home-rules.sh [--check] <AGENTS.md or CLAUDE.md>" >&2
  exit 2
fi
file=$1
seed="$(cd "$(dirname "$0")/../seeds" && pwd)/home-rules.md"
[ -f "$seed" ] || { echo "home-rules.sh: no seed at $seed" >&2; exit 1; }

if [ -n "$check" ]; then
  if ! grep -q '^## Home[[:space:]]*$' "$file"; then
    echo absent
    exit 0
  fi
  # The section runs to the next "## " heading or the end; blank lines are
  # held back until a line follows them, so trailing ones drop out.
  section=$(awk '
    in_home && /^## / { exit }
    /^## Home[[:space:]]*$/ { in_home = 1; print; next }
    in_home && /^[[:space:]]*$/ { blanks++; next }
    in_home { for (; blanks > 0; blanks--) print ""; print }' "$file")
  if [ "$section" = "$(cat "$seed")" ]; then echo "in step"; else echo differs; fi
  exit 0
fi

if grep -q '^## Home[[:space:]]*$' "$file"; then
  action=replaced
  awk -v seed="$seed" '
    in_home && /^## / { in_home = 0; for (; blanks > 0; blanks--) print "" }
    in_home { if ($0 ~ /^[[:space:]]*$/) blanks++; else blanks = 0; next }
    /^## Home[[:space:]]*$/ { while ((getline l < seed) > 0) print l; in_home = 1; blanks = 0; next }
    { print }
    END { for (; blanks > 0; blanks--) print "" }
  ' "$file" >"$file.tmp"
else
  action=added
  awk -v seed="$seed" '
    !done && /^## Agent skills[[:space:]]*$/ { while ((getline l < seed) > 0) print l; print ""; done = 1 }
    { print }
    END { if (!done) { print ""; while ((getline l < seed) > 0) print l } }
  ' "$file" >"$file.tmp"
fi && mv "$file.tmp" "$file" && echo "$action the ## Home section in $file"
