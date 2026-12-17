#!/bin/sh
# Cleans up after a merged PR: a ticket worktree and its branch, or a spec's
# integration branch. It refuses while the branch's PR is not merged, while
# the local branch has commits the merged PR lacks, and while the shared
# pre-commit hook runs from the worktree to remove. Then it removes the
# worktree, force-deletes the local branch, prunes origin/<branch> once
# origin no longer has it, and fast-forwards the main checkout when it is on
# the default branch and git can do so without overwriting a local change.
# It never deletes a remote branch.
#
# Usage: sh finish.sh <ticket worktree>
#        sh finish.sh <spec branch>   (from inside the main checkout)
# An argument that is a folder is a ticket worktree; any other is a branch.
#
# Prints one line per completed step. A refusal goes to stderr as
# "refused: <kind>: ..." with its fix, exits 1 and changes nothing.

. "$(dirname "$0")/lib.sh"

if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo 'usage: sh finish.sh <ticket worktree> | <spec branch>' >&2
  exit 2
fi

if [ -d "$1" ]; then
  worktree=$(cd "$1" && pwd)
  checkout=$(main_checkout "$worktree") || exit 1
  [ "$(cd "$worktree" && pwd -P)" != "$(cd "$checkout" && pwd -P)" ] ||
    refuse "not a worktree" "$worktree is the main checkout" "pass a ticket worktree, or a spec's branch name"
  branch=$(git -C "$worktree" symbolic-ref --quiet --short HEAD) ||
    refuse "no branch" "$worktree is not on a branch" "pass a ticket worktree on its ticket branch"
else
  worktree=
  branch=$1
  checkout=$(main_checkout .) ||
    refuse "not in a checkout" "$(pwd) is not in a git checkout" "run it from the project's main checkout"
fi

prs=$(cd "$checkout" && gh pr list --head "$branch" --state all \
  --json number,state,url,headRefOid --jq '.[] | [.number, .state, .url, .headRefOid] | @tsv') || exit 1
[ -n "$prs" ] || refuse "no PR" "no PR from $branch" "open the PR and get it merged first"
merged=$(printf '%s\n' "$prs" | awk -F '\t' '$2 == "MERGED" { print; exit }')
if [ -z "$merged" ]; then
  newest=$(printf '%s\n' "$prs" | head -n 1)
  refuse "unmerged PR" \
    "PR #$(echo "$newest" | cut -f 1) ($(echo "$newest" | cut -f 3)) is $(echo "$newest" | cut -f 2), not MERGED" \
    "wait until the PR is merged on GitHub, then rerun"
fi
number=$(echo "$merged" | cut -f 1)
pr_head=$(echo "$merged" | cut -f 4)
echo "PR #$number is merged: $(echo "$merged" | cut -f 3)"

if [ -n "$worktree" ]; then
  head=$(git -C "$worktree" rev-parse HEAD) || exit 1
  if [ "$head" = "$pr_head" ]; then
    echo "$branch head matches the merged PR's head $pr_head"
  else
    git -C "$worktree" fetch -q origin "pull/$number/head" ||
      refuse "no PR head" "could not fetch PR #$number's head from origin to compare it with $branch" \
        "check the network and origin, then rerun"
    git -C "$worktree" merge-base --is-ancestor "$head" "$pr_head"
    case $? in
      0) echo "$branch head $head is an ancestor of the merged PR's head $pr_head: the PR gained commits on GitHub" ;;
      1) refuse "unmerged commits" \
        "$branch head $head is not PR #$number's head $pr_head nor an ancestor of it" \
        "open a new PR for the extra commits, or drop them if they are not wanted" ;;
      *) refuse "no PR head" "could not compare $branch head $head with PR #$number's head $pr_head" \
        "check that the worktree's repository is intact, then rerun" ;;
    esac
  fi
  status=$(git -C "$worktree" status --porcelain) || exit 1
  [ -z "$status" ] || refuse "uncommitted changes" "$worktree has uncommitted changes:
$status" "commit and ship them in a new PR, or discard them if they are not wanted"
  echo "worktree is clean"
  refuse_hook_inside "$checkout" "$worktree"
  local_head=$head
else
  local_head=$(git -C "$checkout" for-each-ref --format='%(objectname)' "refs/heads/$branch") || exit 1
  if [ -n "$local_head" ]; then
    [ "$local_head" = "$pr_head" ] || refuse "unmerged commits" \
      "$branch head $local_head is not PR #$number's head $pr_head" \
      "open a new PR for the extra commits, or drop them if they are not wanted"
    echo "$branch head matches the merged PR's head $pr_head"
    holder=$(git -C "$checkout" worktree list --porcelain |
      awk -v want="branch refs/heads/$branch" '/^worktree / { path = substr($0, 10) } $0 == want { print path; exit }')
    [ -z "$holder" ] || refuse "checked out" "$branch is checked out in $holder, so it can't be deleted" \
      "switch $holder to another branch, then rerun"
  fi
fi

remote=$(git -C "$checkout" ls-remote --heads origin "$branch" 2>&1) ||
  refuse "origin unreachable" "could not ask origin for $branch: $remote" "check the network and origin, then rerun"
stale=yes
case $remote in
  *"	refs/heads/$branch"*) stale= ;;
esac

if [ -n "$worktree" ]; then
  step git -C "$checkout" worktree remove "$worktree"
  echo "removed worktree $worktree"
fi
if [ -n "$local_head" ]; then
  # Force-delete is safe: the checks above show the merged PR holds every commit.
  step git -C "$checkout" branch -q -D "$branch"
  echo "deleted local branch $branch"
else
  echo "no local $branch to delete"
fi
if [ -n "$stale" ]; then
  step git -C "$checkout" update-ref -d "refs/remotes/origin/$branch"
  echo "pruned the stale remote-tracking ref origin/$branch"
else
  echo "origin still has $branch, so origin/$branch was kept"
fi

# Prints why the main checkout's default branch $1 was not fast-forwarded.
# A skip never fails the run: the cleanup above is already done.
skipped() {
  echo "skipped fast-forwarding the main checkout's $1: $2. To update it by hand, run \`git -C $checkout pull --ff-only\`"
}

# Fast-forwards the main checkout's default branch to origin's. No local work
# is lost: a checkout on another branch or with local commits is skipped, and
# git refuses a merge that would overwrite a local change.
fast_forward() {
  default=$(git -C "$checkout" ls-remote --symref origin HEAD 2>/dev/null |
    sed -n 's#^ref: refs/heads/\([^	]*\)	HEAD$#\1#p')
  if [ -z "$default" ]; then
    skipped "default branch" "could not read origin's default branch"
    return
  fi
  tracking=origin/$default
  if ! err=$(git -C "$checkout" fetch -q origin 2>&1); then
    skipped "$default" "the fetch failed: $(echo "$err" | tr '\n' ' ')"
    return
  fi
  if ! current=$(git -C "$checkout" symbolic-ref --quiet --short HEAD); then
    skipped "$default" "the main checkout is not on a branch"
    return
  fi
  if [ "$current" != "$default" ]; then
    skipped "$default" "the main checkout is on $current, not $default"
    return
  fi
  ahead=$(git -C "$checkout" rev-list --count "$tracking..$default")
  if [ "$ahead" -ne 0 ]; then
    skipped "$default" "$default has $ahead local commit(s) $tracking lacks"
    return
  fi
  old=$(git -C "$checkout" rev-parse --short "$default")
  new=$(git -C "$checkout" rev-parse --short "$tracking")
  if [ "$old" = "$new" ]; then
    echo "$default is already up to date with $tracking"
  elif ! err=$(git -C "$checkout" merge --ff-only -q "$tracking" 2>&1); then
    skipped "$default" "git refused the merge: $(echo "$err" | tr '\n' ' ')"
  else
    echo "fast-forwarded $default from $old to $new"
  fi
}
fast_forward
