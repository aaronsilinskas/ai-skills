#!/bin/sh
#
# level.sh: places a PR at a risk level, from a registry page and the PR's
# changed paths, read from stdin one per line as `gh pr diff --name-only`
# prints them:
#
#   sh "${CLAUDE_SKILL_DIR}/scripts/level.sh" projects/<page>.md <paths
#
# It prints two lines and exits 0:
#
#   level: docs only | everything else
#   set by: <what set the level>
#
# The levels, lowest risk first:
#
#   docs only        every changed path is outside the page's code_paths;
#                    set by: no changed path is under code_paths
#   everything else  a changed path is under code_paths;
#                    set by: <path> (under code_paths entry <entry>)
#                    or the page has no code_paths key, or a code_paths
#                    with no list (empty, true or false) or with an entry
#                    not relative to the repo's root (/x, ./x or ..);
#                    set by: names which
#
# `code_paths: ,` declares a project with no code, so its every PR is docs
# only. lib.sh's classify says how an entry covers a path.
#
# It exits 2, printing nothing on stdout, for a missing page, a page with no
# frontmatter, or no changed path on stdin.

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 1 ]; then
  echo "usage: level.sh <page> <paths" >&2
  exit 2
fi
page=$1
need_page level.sh "$page"

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
trap 'exit 2' INT TERM
grep -v '^[[:space:]]*$' >"$tmp/paths"
if [ ! -s "$tmp/paths" ]; then
  echo "level.sh: no changed path on stdin" >&2
  exit 2
fi

if ! has_key "$page" code_paths; then
  echo "level: everything else"
  echo "set by: the page has no code_paths key"
  exit 0
fi

value=$(page_key "$page" code_paths)
case $value in '' | true | false)
  echo "level: everything else"
  echo "set by: the page's code_paths is not a list: '$value'"
  exit 0
  ;;
esac
bad=$(printf '%s\n' "$value" | tr ',' '\n' | sed 's/^[[:blank:]]*//; s/[[:blank:]]*$//' | grep -E '^(/|\./)|(^|/)\.\.(/|$)' | head -n 1)
if [ -n "$bad" ]; then
  echo "level: everything else"
  echo "set by: the code_paths entry $bad is not relative to the repo's root"
  exit 0
fi

classify "$value" <"$tmp/paths" | awk -F '\t' '$2 != "" { print "set by: " $1 " (under code_paths entry " $2 ")"; exit }' >"$tmp/hit"
if [ -s "$tmp/hit" ]; then
  echo "level: everything else"
  cat "$tmp/hit"
else
  echo "level: docs only"
  echo "set by: no changed path is under code_paths"
fi
