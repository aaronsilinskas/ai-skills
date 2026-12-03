#!/bin/sh
# Checks the folder add mode was given against the home the current directory
# is in, the home's root. Prints the first refusal that applies, or "ok":
#   "refused: not a git checkout"
#   "refused: not its checkout's root"
#   "refused: the home's own repo"     (any checkout of the home's repo)
#   "refused: inside the home"
#
# Usage: sh add-check.sh "<path>"
# Quote the path so the shell keeps a leading ~, which is expanded here.

. "$(dirname "$0")/lib.sh"

if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo 'usage: sh add-check.sh "<path>"' >&2
  exit 2
fi
dir=$(expand_tilde "$1")
home_git=$(cd "$(git rev-parse --git-common-dir)" && pwd -P) || exit 1
main=$(dirname "$home_git")
root=$(pwd -P)
if ! real=$(cd "$dir" 2>/dev/null && pwd -P) || ! top=$(git -C "$real" rev-parse --show-toplevel 2>/dev/null); then
  echo "refused: not a git checkout"
elif [ "$real" != "$(cd "$top" && pwd -P)" ]; then
  echo "refused: not its checkout's root"
elif [ "$(cd "$real" && cd "$(git rev-parse --git-common-dir)" && pwd -P)" = "$home_git" ]; then
  echo "refused: the home's own repo"
else
  case "$real/" in
    "$root"/* | "$main"/*) echo "refused: inside the home" ;;
    *) echo "ok" ;;
  esac
fi
