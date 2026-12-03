#!/bin/sh
# Prints the Installation section of Matt Pocock's skills README, from its
# "## Installation" heading to the next "## " heading, read from GitHub with
# gh. Prints "not read: " and the reason when gh fails or the README has no
# such section.
#
# Usage: sh install-docs.sh

if [ $# -ne 0 ]; then
  echo "usage: sh install-docs.sh" >&2
  exit 2
fi
if ! readme=$(gh api repos/mattpocock/skills/readme -H 'Accept: application/vnd.github.raw' 2>&1); then
  printf 'not read: %s\n' "$(printf '%s\n' "$readme" | head -n 1)"
  exit 0
fi
printf '%s\n' "$readme" | awk '
  /^## Installation/ { p = 1; print; next }
  p && /^## / { exit }
  p
  END { if (!p) print "not read: the README has no ## Installation section" }'
