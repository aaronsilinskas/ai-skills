#!/bin/sh
# Prints "new home" or "existing home": existing when a page in projects/,
# README.md aside, has a frontmatter path: naming this repo's root, as the
# home path (from ~ when under $HOME) or absolute.
#
# Usage: sh new-home.sh
# Run from anywhere inside the repo.

root=$(git rev-parse --show-toplevel) || exit 1
cd "$root" || exit 1
case "$root/" in "$HOME"/*) home_path="~${root#"$HOME"}" ;; *) home_path=$root ;; esac
paths=$(find projects -maxdepth 1 -type f -name '*.md' ! -name README.md -exec awk '
  FNR == 1 && $0 != "---" { nextfile }
  FNR > 1 && $0 == "---" { nextfile }
  FNR > 1 && sub(/^path: */, "") { print; nextfile }' {} + 2>/dev/null)
if printf '%s\n' "$paths" | grep -Fxq -e "$home_path" -e "$root"; then
  echo "existing home"
else
  echo "new home"
fi
