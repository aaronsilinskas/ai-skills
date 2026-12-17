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
# "refused: <kind>: ..." with its fix, exits 1 and pushes nothing. The kinds
# are the first argument of each `refuse` call here and in lib.sh.

. "$(dirname "$0")/lib.sh"

if [ $# -ne 3 ] || [ ! -d "$1" ] || [ -z "$2" ] || [ -z "$3" ]; then
  echo 'usage: sh integrate.sh <ticket worktree> <spec number> "<check command>"' >&2
  exit 2
fi
ticket_worktree "$1"
spec=$2
check=$3
target=spec-$spec
base=origin/$target

refuse_uncommitted "commit them (or discard them) so the integration holds everything you tested"
refuse_hook_inside "$checkout" "$worktree"

# A fetch changes no work, so the checks below compare against origin's tip.
step git -C "$checkout" fetch -q origin
echo "fetched origin in $checkout"

git -C "$worktree" rev-parse --verify --quiet "$base" >/dev/null ||
  refuse "no integration branch" "origin has no $target" "start the integration branch $target on origin first"
ahead=$(git -C "$worktree" rev-list --count "$base..HEAD") || exit 1
[ "$ahead" -gt 0 ] || refuse "no commits ahead" "$branch has no commits ahead of $base" \
  "commit the ticket's work before integrating it"
echo "$ahead commit(s) ahead of $base"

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
