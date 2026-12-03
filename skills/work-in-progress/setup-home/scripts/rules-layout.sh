#!/bin/sh
# Prints the layout of the home's rules files, in the current directory, the
# home's root, one line per file:
#   "<file>: absent"
#   "<file>: present", then ", holds ## Home" when it has a ## Home line, and
#   for CLAUDE.md ", only imports AGENTS.md" when every line that isn't blank
#   is @AGENTS.md
#
# Usage: sh rules-layout.sh

if [ $# -ne 0 ]; then
  echo "usage: sh rules-layout.sh" >&2
  exit 2
fi
for f in AGENTS.md CLAUDE.md; do
  if [ ! -f "$f" ]; then echo "$f: absent"; continue; fi
  s="$f: present"
  grep -q '^## Home[[:space:]]*$' "$f" && s="$s, holds ## Home"
  if [ "$f" = CLAUDE.md ] && grep -q '^[[:space:]]*@AGENTS\.md[[:space:]]*$' "$f" &&
    ! grep -qv -e '^[[:space:]]*$' -e '^[[:space:]]*@AGENTS\.md[[:space:]]*$' "$f"; then
    s="$s, only imports AGENTS.md"
  fi
  echo "$s"
done
