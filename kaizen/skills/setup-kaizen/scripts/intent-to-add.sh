#!/bin/sh
#
# intent-to-add.sh: marks the setup files intent-to-add, so the leak check,
# which searches tracked files, reads them too. Run it from the home's root:
#
#   sh <skill base directory>/scripts/intent-to-add.sh [<file>...]
#
# It marks each untracked setup file, the ones end-report.sh lists as
# `(untracked)`: a file the run created, one it edited that an earlier setup
# left uncommitted, and one /setup-home wrote that the run didn't touch. Each
# <file> named is marked too, for a file the run wrote outside the setup files.
#
# Each untracked file is marked with `git add -N`, which records its path and
# none of its content. A named file that is tracked is left as it is; an
# ignored or absent one is reported and left. It prints one line per file, and
# exits non-zero when any file could not be marked.

. "$(dirname "$0")/lib.sh"

rc=0
for f in "$@"; do
  if [ ! -e "$f" ]; then
    echo "absent, not marked: $f"
    rc=1
  elif [ -n "$(git ls-files --others --exclude-standard -- "$f")" ]; then
    if git add -N -- "$f"; then
      echo "intent-to-add: $f"
    else
      rc=1
    fi
  elif git ls-files --error-unmatch -- "$f" >/dev/null 2>&1; then
    echo "already tracked: $f"
  else
    echo "ignored, not marked: $f"
    rc=1
  fi
done

untracked=$(untracked_setup) || exit 2
[ -n "$untracked" ] || exit "$rc"
printf '%s\n' "$untracked" | while IFS= read -r f; do
  git add -N -- "$f" || exit 1
  echo "intent-to-add: $f"
done || rc=1
exit "$rc"
