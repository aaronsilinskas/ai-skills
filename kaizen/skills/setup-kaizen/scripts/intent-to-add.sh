#!/bin/sh
#
# intent-to-add.sh: marks the files a run wrote intent-to-add, so the leak
# check, which searches tracked files, reads them too. Run it from the home's
# root, naming each file a write created or edited as its own argument:
#
#   sh <skill base directory>/scripts/intent-to-add.sh kaizen.toml AGENTS.md projects/<page>.md
#
# Each untracked file is marked with `git add -N`, which records its path and
# none of its content: a file the run created, or one it edited that an
# earlier setup left uncommitted. A tracked file is left as it is; an ignored
# or absent one is reported and left. It prints one line per file, and exits non-zero
# when any file could not be marked.

if [ "$#" -eq 0 ]; then
  echo "usage: intent-to-add.sh <file>..." >&2
  exit 2
fi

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
exit "$rc"
