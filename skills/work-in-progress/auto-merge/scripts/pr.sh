#!/bin/sh
#
# pr.sh: PR mode. Places a PR at a risk level and, when the home AGENTS.md
# line allows that level for the project, turns on the PR's auto-merge. Run it
# from the home's root, with the project's registry page and the PR's number:
#
#   sh "${CLAUDE_SKILL_DIR}/scripts/pr.sh" projects/<page>.md <pr>
#
# It reads the PR's changed paths with `gh pr diff --name-only` on the page's
# `github` repo, places them as level.sh does, and reads the levels allowed
# for the project (the page's name) as `allow.sh read` does. Then it prints:
#
#   level: <level>                 as level.sh prints it
#   set by: <what set the level>   as level.sh prints it
#   allowed: <levels> | none (<reason>)
#   outcome: auto-merge turned on, with --<method>
#        or: not merged: <level> is not allowed for <project>
#        or: not merged: <reason gh failed>
#
# The method is the repo's default: the first it allows of merge commit,
# squash and rebase, in GitHub's order, as `gh repo view` reports them.
# A level not allowed changes nothing on GitHub.
#
# It exits 0 when the outcome is known, auto-merge on or not; 1 when a gh call
# fails, with gh's message on stderr; and 2 for a bad page or an AGENTS.md
# line allow.sh can't read, with nothing turned on.

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 2 ]; then
  echo "usage: pr.sh <page> <pr>" >&2
  exit 2
fi
page=$1 pr=$2
need_page pr.sh "$page"
project=$(basename "$page" .md)
github=$(page_key "$page" github)
if [ -z "$github" ]; then
  echo "pr.sh: $page has no github key; run /setup-home" >&2
  exit 2
fi

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT

if ! gh pr diff "$pr" -R "$github" --name-only >"$tmp/paths"; then
  echo "outcome: not merged: gh pr diff failed"
  exit 1
fi
sh "$(dirname "$0")/level.sh" "$page" <"$tmp/paths" >"$tmp/level" || exit 2
cat "$tmp/level"
level=$(sed -n 's/^level: //p' "$tmp/level")

sh "$(dirname "$0")/allow.sh" read "$project" >"$tmp/allowed"
case $? in
0 | 1) cat "$tmp/allowed" ;;
*)
  cat "$tmp/allowed"
  echo "outcome: not merged: the auto-merge line in AGENTS.md can't be read"
  exit 2
  ;;
esac
allowed=$(sed -n 's/^allowed: //p' "$tmp/allowed")
case ", $allowed," in
*", $level,"*) ;;
*)
  echo "outcome: not merged: $level is not allowed for $project"
  exit 0
  ;;
esac

if ! gh repo view "$github" --json mergeCommitAllowed,squashMergeAllowed,rebaseMergeAllowed \
  --jq '[.mergeCommitAllowed, .squashMergeAllowed, .rebaseMergeAllowed] | map(tostring) | join(" ")' >"$tmp/methods"; then
  echo "outcome: not merged: gh repo view failed"
  exit 1
fi
method=
read -r merge squash rebase <"$tmp/methods"
if [ "$merge" = true ]; then
  method=merge
elif [ "$squash" = true ]; then
  method=squash
elif [ "$rebase" = true ]; then
  method=rebase
fi
if [ -z "$method" ]; then
  echo "outcome: not merged: $github allows no merge method"
  exit 1
fi

if ! gh pr merge "$pr" -R "$github" --auto "--$method" >&2; then
  echo "outcome: not merged: gh pr merge failed"
  exit 1
fi
echo "outcome: auto-merge turned on, with --$method"
