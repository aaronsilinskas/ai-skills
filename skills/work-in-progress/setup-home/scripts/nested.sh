#!/bin/sh
# Refuses a home inside another: a folder above the repo's root that holds a
# projects/ folder and an AGENTS.md or CLAUDE.md with a ## Home line. The
# repo's own main checkout is no other home, so a linked worktree inside it
# passes. Prints "refused: this repo sits inside another home", never the
# other home's path, or "ok".
#
# Usage: sh nested.sh
# Run from anywhere inside the repo.

if [ $# -ne 0 ]; then
  echo "usage: sh nested.sh" >&2
  exit 2
fi
root=$(git rev-parse --show-toplevel) || exit 1
main=$(cd "$root" && cd "$(git rev-parse --git-common-dir)/.." && pwd -P) || exit 1
d=$(dirname "$(cd "$root" && pwd -P)")
while [ "$d" != / ]; do
  if [ "$d" != "$main" ] && [ -d "$d/projects" ]; then
    for f in AGENTS.md CLAUDE.md; do
      if [ -f "$d/$f" ] && grep -q '^## Home[[:space:]]*$' "$d/$f"; then
        echo "refused: this repo sits inside another home"
        exit 0
      fi
    done
  fi
  d=$(dirname "$d")
done
echo ok
