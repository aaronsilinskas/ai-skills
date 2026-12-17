#!/bin/sh
# Integrates a spec ticket: merges its worktree's branch with --no-ff into
# origin/spec-<N> in a scratch worktree, runs the check command there, pushes
# the merge to spec-<N> without force, then removes the scratch worktree, the
# ticket worktree and the ticket's local branch. The ticket branch is never
# pushed, and neither the main checkout nor the ticket worktree is changed
# by the merge.
#
# Usage: sh integrate.sh <ticket worktree> <spec number> "<check command>"
# The check command runs from the scratch worktree's root; "none" skips it.
#
# Prints one line per completed step. A refusal goes to stderr as
# "refused: <kind>: ..." with its fix, exits 1 and pushes nothing. Kinds:
#   uncommitted changes   no commits ahead   pre-commit hook
#   conflict (with the conflicting files)   failing check   push race

. "$(dirname "$0")/lib.sh"

if [ $# -ne 3 ] || [ ! -d "$1" ] || [ -z "$2" ] || [ -z "$3" ]; then
  echo 'usage: sh integrate.sh <ticket worktree> <spec number> "<check command>"' >&2
  exit 2
fi
worktree=$(cd "$1" && pwd)
spec=$2
check=$3
target=spec-$spec
base=origin/$target

checkout=$(main_checkout "$worktree") || exit 1
branch=$(git -C "$worktree" symbolic-ref --quiet --short HEAD) ||
  refuse "no branch" "$worktree is not on a branch" "pass the ticket worktree the orchestrator made"

status=$(git -C "$worktree" status --porcelain) || exit 1
[ -z "$status" ] || refuse "uncommitted changes" "$worktree has uncommitted changes:
$status" "commit them (or discard them) so the integration holds everything you tested"
echo "worktree is clean"

git -C "$worktree" rev-parse --verify --quiet "$base" >/dev/null ||
  refuse "no integration branch" "$worktree has no $base" "start the integration branch spec-$spec on origin first"
ahead=$(git -C "$worktree" rev-list --count "$base..HEAD") || exit 1
[ "$ahead" -gt 0 ] || refuse "no commits ahead" "$branch has no commits ahead of $base" \
  "commit the ticket's work before integrating it"
echo "$ahead commit(s) ahead of $base"

refuse_hook_inside "$checkout" "$worktree"

step git -C "$checkout" fetch -q origin
echo "fetched origin in $checkout"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/integrate.XXXXXX") || exit 1
scratch=$tmp/scratch
cleanup() {
  if [ -d "$scratch" ]; then
    git -C "$checkout" worktree remove --force "$scratch" && echo "removed scratch worktree $scratch"
  fi
  rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

step git -C "$checkout" worktree add -q --detach "$scratch" "$base"
merged_on=$(git -C "$scratch" rev-parse HEAD) || exit 1
echo "added scratch worktree $scratch at $base"

if ! git -C "$scratch" merge -q --no-ff -m "Integrate $branch into $target" "$branch" >"$tmp/merge.log" 2>&1; then
  conflicts=$(git -C "$scratch" diff --name-only --diff-filter=U)
  if [ -z "$conflicts" ]; then
    cat "$tmp/merge.log" >&2
    echo "error: the merge failed with no conflicting files" >&2
    exit 1
  fi
  git -C "$scratch" merge --abort
  refuse "conflict" "$branch conflicts with $base in:
$conflicts" "in $worktree, merge $base into $branch, resolve those files and commit, then rerun"
fi
echo "merged $branch into $base"

if [ "$check" = none ]; then
  echo "skipped the check: the project declares none"
elif (cd "$scratch" && sh -c "$check") >"$tmp/check.log" 2>&1; then
  echo "check passed: $check"
else
  refuse "failing check" "the check failed on the merged result ($check):
$(tail -n 30 "$tmp/check.log")" "fix the ticket in its worktree and commit, then rerun"
fi

if ! git -C "$scratch" push -q origin "HEAD:refs/heads/$target" 2>"$tmp/push.log"; then
  tip=$(git -C "$scratch" ls-remote origin "refs/heads/$target" | cut -f 1)
  if [ -n "$tip" ] && [ "$tip" != "$merged_on" ]; then
    refuse "push race" "origin's $target moved since the fetch" \
      "rerun, which merges and checks against the new tip"
  fi
  cat "$tmp/push.log" >&2
  echo "error: the push to $target failed; nothing was pushed" >&2
  exit 1
fi
echo "pushed the merge to $target"
cleanup

step git -C "$checkout" worktree remove "$worktree"
echo "removed worktree $worktree"
# Force-delete is safe: the branch is merged into the integration branch just pushed.
step git -C "$checkout" branch -q -D "$branch"
echo "deleted local branch $branch"
