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
#                    or the page has no code_paths key;
#                    set by: the page has no code_paths key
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

hit=$(classify "$(page_key "$page" code_paths)" <"$tmp/paths" | awk -F '\t' '$2 != "" { print; exit }')
if [ -n "$hit" ]; then
  echo "level: everything else"
  printf 'set by: %s (under code_paths entry %s)\n' "${hit%%	*}" "${hit#*	}"
else
  echo "level: docs only"
  echo "set by: no changed path is under code_paths"
fi
