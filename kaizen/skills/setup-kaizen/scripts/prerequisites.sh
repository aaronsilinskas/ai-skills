#!/bin/sh
#
# prerequisites.sh: setup-kaizen's Prerequisites check. Run it from anywhere in
# the home's repo:
#
#   sh <skill base directory>/scripts/prerequisites.sh
#
# It takes no arguments: it finds the home's root with git, and the seed list
# in the seeds/ folder beside this script. It prints one line per missing
# prerequisite, one line for all that /setup-home has yet to write, and a
# `stop:` line when the issue tracker is not GitHub Issues.
#
# It also prints what later sections read: when origin names a GitHub repo, a
# `github: <owner>/<repo>` line naming it, never the remote's URL; and for
# the home's page, a `home page: <page>, public: <true|false>` line. So only
# those lines print when everything is present.
#
# The tracker is GitHub Issues when docs/agents/issue-tracker.md has the shape
# of /setup-matt-pocock-skills' GitHub template, or of this skill's own seed
# that replaces it: its first line is `# Issue tracker: GitHub`, and it names
# `gh issue create` or `kaizen issue publish`. A doc that only mentions
# `gh issue` is another tracker.
#
# It exits 1 when it printed a `missing` or `stop:` line, and 0 otherwise.

. "$(dirname "$0")/lib.sh"

rc=0
missing() {
  echo "$1"
  rc=1
}

command -v kaizen >/dev/null || missing "missing: kaizen on the PATH"
root=$(home_root) || exit 2
cd "$root" || exit 2

pages=$(home_page "$root")
from_setup_home=
if [ -z "$pages" ]; then
  from_setup_home="the home's page in projects/"
else
  page=$(printf '%s\n' "$pages" | sed -n 1p)
  public=false
  [ "$(page_key "$page" public)" = true ] && public=true
  echo "home page: $page, public: $public"
fi
home_rules=
for f in AGENTS.md CLAUDE.md; do
  [ -f "$f" ] && grep -q '^## Home[[:space:]]*$' "$f" && home_rules=1
done
[ -n "$home_rules" ] || from_setup_home="${from_setup_home:+$from_setup_home, }the ## Home section"
[ -z "$from_setup_home" ] || missing "missing, from /setup-home: $from_setup_home"

tracker=docs/agents/issue-tracker.md
if [ ! -f "$tracker" ]; then
  missing "missing, from /setup-matt-pocock-skills: $tracker"
elif ! { sed -n 1p "$tracker" | grep -q '^# Issue tracker: GitHub[[:space:]]*$' &&
  grep -q -e '`gh issue create' -e '`kaizen issue publish' "$tracker"; }; then
  missing "stop: the issue tracker in $tracker is not GitHub Issues, and setup-kaizen sets up only GitHub Issues homes"
fi

url=$(git remote get-url origin 2>/dev/null)
repo=$(printf '%s\n' "$url" | sed -nE 's#^(https://([^@/]*@)?|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\3#p' | sed 's/\.git$//')
if [ -z "$url" ]; then
  missing "missing: an origin remote"
elif [ -z "$repo" ]; then
  missing "missing: a GitHub origin"
else
  echo "github: $repo"
  gh repo view "$repo" >/dev/null 2>&1 || missing "missing: gh can't reach the origin repo"
fi

sets=$(sed -nE 's/^\| ([^|]+) \| `([^`]+)` \|.*/\2 \1/p' "$seeds_dir/prerequisite-skills.md")
while read -r marker set; do
  [ -n "$marker" ] || continue
  found=
  for d in .claude/skills .agents/skills "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    [ -d "$d/$marker" ] && found=1 && break
  done
  [ -n "$found" ] || missing "missing skill set: $set (no $marker)"
done <<SETS
$sets
SETS
exit "$rc"
