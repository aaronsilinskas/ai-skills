#!/bin/sh
#
# prerequisites.sh: setup-kaizen's Prerequisites check. Run it from anywhere in
# the home's repo:
#
#   sh <skill base directory>/scripts/prerequisites.sh
#
# It takes no arguments: it finds the home's root with git, and the seed list
# in the seeds/ folder beside this script. It prints one line per missing
# prerequisite, one line for all that /setup-home has yet to write, and, when
# origin names a GitHub repo, a `github: <owner>/<repo>` line naming it, never
# the remote's URL. So only the `github:` line prints when everything is
# present.

seeds=$(cd "$(dirname "$0")/../seeds" && pwd)
command -v kaizen >/dev/null || echo "missing: kaizen on the PATH"
root=$(git rev-parse --show-toplevel) || exit 1
cd "$root" || exit 1
case "$root/" in "$HOME"/*) home_path="~${root#"$HOME"}" ;; *) home_path=$root ;; esac
paths=$(find projects -maxdepth 1 -type f -name '*.md' ! -name README.md -exec awk '
  FNR == 1 && $0 != "---" { nextfile }
  FNR > 1 && $0 == "---" { nextfile }
  FNR > 1 && sub(/^path: */, "") { print; nextfile }' {} + 2>/dev/null)
sh=
printf '%s\n' "$paths" | grep -Fxq -e "$home_path" -e "$root" || sh="the home's page in projects/"
rules=
for f in AGENTS.md CLAUDE.md; do
  [ -f "$f" ] && grep -q '^## Home *$' "$f" && rules=1
done
[ -n "$rules" ] || sh="${sh:+$sh, }the ## Home section"
[ -z "$sh" ] || echo "missing, from /setup-home: $sh"
url=$(git remote get-url origin 2>/dev/null)
repo=$(printf '%s\n' "$url" | sed -nE 's#^(https://([^@/]*@)?|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\3#p' | sed 's/\.git$//')
if [ -z "$url" ]; then
  echo "missing: an origin remote"
elif [ -z "$repo" ]; then
  echo "missing: a GitHub origin"
else
  echo "github: $repo"
  gh repo view "$repo" >/dev/null 2>&1 || echo "missing: gh can't reach the origin repo"
fi
sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$seeds/prerequisite-skills.md" | while read -r m set; do
  for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    [ -d "$d/$m" ] && continue 2
  done
  echo "missing skill set: $set (no $m)"
done
