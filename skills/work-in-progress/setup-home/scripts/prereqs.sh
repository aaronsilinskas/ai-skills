#!/bin/sh
# Checks every prerequisite of this skill in the current directory, the
# home's root, and prints one line per missing one, in the order the report
# lists them, or "ok" when nothing is missing:
#   "missing skill set: <set> (no <marker>)"   per set on the seed list, in
#                                              its order
#   "missing, from /setup-matt-pocock-skills: <the block and files>"
#   "missing: python3"
#   "missing: gh signed in"
#   "missing: an origin remote"
#   "missing: a GitHub origin"
#   "missing: gh can't reach the origin repo"  (skipped while gh is signed out)
# It tests presence only, never a version or a lock file. The remote URL is
# parsed and never printed, since an HTTPS remote can carry a token.
#
# Usage: sh prereqs.sh --markers
#        sh prereqs.sh [<marker> ...]
#
#   --markers    prints the marker skill of each set on the seed list,
#                seeds/prerequisite-skills.md, one per line
#   <marker>...  the markers the session lists among its skills; a set whose
#                marker is not passed is present when the marker is a folder,
#                or a link to one, in .claude/skills/ or .agents/skills/, in
#                the repo or the user's home folder

script_dir=$(cd "$(dirname "$0")" && pwd) || exit 1
. "$script_dir/lib.sh"
list=$script_dir/../seeds/prerequisite-skills.md
[ -f "$list" ] || { echo "prereqs.sh: no seed list at $list" >&2; exit 1; }

if [ "${1-}" = --markers ]; then
  [ $# -eq 1 ] || { echo "usage: sh prereqs.sh --markers | [<marker> ...]" >&2; exit 2; }
  sed -nE 's/^\| [^|]+ \| `([^`]+)` \|.*/\1/p' "$list"
  exit 0
fi
listed=" $* "

{
  sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$list" | while read -r m set; do
    case $listed in *" $m "*) continue ;; esac
    for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
      [ -d "$d/$m" ] && continue 2
    done
    echo "missing skill set: $set (no $m)"
  done
  block=
  for f in AGENTS.md CLAUDE.md; do
    [ -f "$f" ] && grep -q '^## Agent skills' "$f" && block=1
  done
  mp=
  [ -n "$block" ] || mp="the ## Agent skills block"
  for f in issue-tracker domain; do
    [ -f "docs/agents/$f.md" ] || mp="${mp:+$mp, }docs/agents/$f.md"
  done
  [ -z "$mp" ] || echo "missing, from /setup-matt-pocock-skills: $mp"
  python3 -c 'import json' >/dev/null 2>&1 || echo "missing: python3"
  auth=1
  gh auth status >/dev/null 2>&1 || { auth=; echo "missing: gh signed in"; }
  repo=$(origin_repo)
  if ! git remote get-url origin >/dev/null 2>&1; then
    echo "missing: an origin remote"
  elif [ -z "$repo" ]; then
    echo "missing: a GitHub origin"
  elif [ -n "$auth" ]; then
    repo_view "$repo" >/dev/null 2>&1 || echo "missing: gh can't reach the origin repo"
  fi
} | awk '{ print } END { if (NR == 0) print "ok" }'
