#!/bin/sh
#
# pr.sh: PR mode. Places a PR at a risk level and, when the home AGENTS.md
# line allows that level for the project, turns on the PR's auto-merge. Run it
# from the home's root, with the project's registry page and the PR's number:
#
#   sh "${CLAUDE_SKILL_DIR}/scripts/pr.sh" projects/<page>.md <pr>
#
# It reads the PR's changed paths with `gh pr diff --name-only` on the page's
# `github` repo, adding the old path of each renamed file from the PR's patch,
# which --name-only leaves out. It places them as level.sh does, and reads
# the levels allowed for the project (the page's name) as `allow.sh read`
# does. Then it prints:
#
#   level: <level>                 as level.sh prints it
#   set by: <what set the level>   as level.sh prints it
#   allowed: <levels> | none (<reason>)
#   outcome: auto-merge turned on, with --<method>
#        or: not merged: <reason>
#
# The method is the repo's default, GitHub's viewerDefaultMergeMethod: the
# method the PR page's merge button offers first. A level not allowed changes
# nothing on GitHub. Every run ends on an `outcome:` line, the earlier lines
# when it got that far.
#
# It exits 0 when the outcome is known, auto-merge on or not; 1 when a gh call
# fails, with gh's message on stderr; and 2, with nothing turned on, for a bad
# argument or page, a PR with no changed path, or an AGENTS.md line allow.sh
# can't read.

. "$(dirname "$0")/lib.sh"

# stop <status> <reason>: prints the outcome and exits.
stop() {
  echo "outcome: not merged: $2"
  exit "$1"
}

[ "$#" -eq 2 ] || stop 2 "usage: pr.sh <page> <pr>"
page=$1 pr=$2
case $pr in '' | *[!0-9]*) stop 2 "not a PR number: $pr" ;; esac
[ -f "$page" ] || stop 2 "no such page: $page"
frontmatter "$page" >/dev/null || stop 2 "$page has no frontmatter block; run /setup-home"
project=$(basename "$page" .md)
github=$(page_key "$page" github)
[ -n "$github" ] || stop 2 "$page has no github key; run /setup-home"

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
trap 'exit 2' INT TERM

gh pr diff "$pr" -R "$github" --name-only >"$tmp/paths" || stop 1 "gh pr diff failed"
gh pr diff "$pr" -R "$github" >"$tmp/patch" || stop 1 "gh pr diff failed"
sed -n 's/^rename from //p' "$tmp/patch" >>"$tmp/paths"
sh "$(dirname "$0")/level.sh" "$page" <"$tmp/paths" >"$tmp/level" || stop 2 "the PR's level could not be set"
cat "$tmp/level"
level=$(sed -n 's/^level: //p' "$tmp/level")

sh "$(dirname "$0")/allow.sh" read "$project" >"$tmp/allowed"
case $? in
0 | 1) cat "$tmp/allowed" ;;
*)
  cat "$tmp/allowed"
  stop 2 "the levels allowed for $project could not be read"
  ;;
esac
allowed=$(sed -n 's/^allowed: //p' "$tmp/allowed")
case ", $allowed," in
*", $level,"*) ;;
*) stop 0 "$level is not allowed for $project" ;;
esac

gh repo view "$github" --json viewerDefaultMergeMethod --jq .viewerDefaultMergeMethod >"$tmp/method" ||
  stop 1 "gh repo view failed"
method=$(tr 'A-Z' 'a-z' <"$tmp/method")
case $method in
merge | squash | rebase) ;;
*) stop 1 "gh reported no default merge method for $github" ;;
esac

gh pr merge "$pr" -R "$github" --auto "--$method" >&2 || stop 1 "gh pr merge failed"
echo "outcome: auto-merge turned on, with --$method"
