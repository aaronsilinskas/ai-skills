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
  ticket_worktree "$1"
else
  worktree=
  branch=$1
  checkout=$(main_checkout .) ||
    refuse "not in a checkout" "$(pwd) is not in a git checkout" "run it from the project's main checkout"
fi

# Refuses because the local branch at $1 has commits the merged PR lacks.
refuse_unmerged_commits() {
  refuse "unmerged commits" "$branch head $1 is not PR #$number's head $pr_head$2" \
    "open a new PR for the extra commits, or drop them if they are not wanted"
}

# Refuses unless the local branch head $local_head, read in the repo at $1, is
# the merged PR's head or an ancestor of it (the PR gained commits on GitHub).
compare_heads() {
  if [ "$local_head" = "$pr_head" ]; then
    echo "$branch head matches the merged PR's head $pr_head"
    return
  fi
  git -C "$1" fetch -q origin "pull/$number/head" ||
    refuse "no PR head" "could not fetch PR #$number's head from origin to compare it with $branch" \
      "check the network and origin, then rerun"
  git -C "$1" merge-base --is-ancestor "$local_head" "$pr_head"
  case $? in
    0) echo "$branch head $local_head is an ancestor of the merged PR's head $pr_head: the PR gained commits on GitHub" ;;
    1) refuse_unmerged_commits "$local_head" " nor an ancestor of it" ;;
    *) refuse "no PR head" "could not compare $branch head $local_head with PR #$number's head $pr_head" \
      "check that the repository at $1 is intact, then rerun" ;;
  esac
}

prs=$(cd "$checkout" && gh pr list --head "$branch" --state all \
  --json number,state,url,headRefOid --jq '.[] | [.number, .state, .url, .headRefOid] | @tsv') || exit 1
[ -n "$prs" ] || refuse "no PR" "no PR from $branch" "open the PR and get it merged first"
merged=$(printf '%s\n' "$prs" | awk -F '\t' '$2 == "MERGED" { print; exit }')
if [ -z "$merged" ]; then
  IFS='	' read -r number state url pr_head <<END
$(printf '%s\n' "$prs" | head -n 1)
END
  refuse "unmerged PR" "PR #$number ($url) is $state, not MERGED" \
    "wait until the PR is merged on GitHub, then rerun"
fi
IFS='	' read -r number state url pr_head <<END
$merged
END
echo "PR #$number is merged: $url"

if [ -n "$worktree" ]; then
  local_head=$(git -C "$worktree" rev-parse HEAD) || exit 1
  compare_heads "$worktree"
  refuse_uncommitted "commit and ship them in a new PR, or discard them if they are not wanted"
  refuse_hook_inside "$checkout" "$worktree"
else
  local_head=$(git -C "$checkout" rev-parse --verify --quiet "refs/heads/$branch") || local_head=
  if [ -n "$local_head" ]; then
    compare_heads "$checkout"
    holder=$(git -C "$checkout" worktree list --porcelain |
      awk -v want="branch refs/heads/$branch" '/^worktree / { path = substr($0, 10) } $0 == want { print path; exit }')
    [ -z "$holder" ] || refuse "checked out" "$branch is checked out in $holder, so it can't be deleted" \
      "switch $holder to another branch, then rerun"
  fi
fi

# ls-remote --exit-code exits 2 when origin answers without the branch.
git -C "$checkout" ls-remote --quiet --exit-code origin "refs/heads/$branch" >/dev/null 2>&1
case $? in
  0) origin_has_branch=yes ;;
  2) origin_has_branch= ;;
  *) refuse "origin unreachable" "could not ask origin for $branch" "check the network and origin, then rerun" ;;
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
if [ -n "$origin_has_branch" ]; then
  echo "origin still has $branch, so origin/$branch was kept"
else
  step git -C "$checkout" update-ref -d "refs/remotes/origin/$branch"
  echo "pruned the stale remote-tracking ref origin/$branch"
fi

# Prints why the main checkout's default branch $1 was not fast-forwarded.
# A skip never fails the run: the cleanup above is already done.
skipped() {
  echo "skipped fast-forwarding the main checkout's $1: $2. To update it by hand, run \`git -C \"$checkout\" pull --ff-only\`"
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
    skipped "$default" "the fetch failed: $(printf '%s\n' "$err" | tr '\n' ' ')"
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
  if ! ahead=$(git -C "$checkout" rev-list --count "$tracking..$default"); then
    skipped "$default" "could not count $default's commits that $tracking lacks"
    return
  fi
  if [ "$ahead" -ne 0 ]; then
    skipped "$default" "$default has $ahead local commit(s) $tracking lacks"
    return
  fi
  old=$(git -C "$checkout" rev-parse --short "$default")
  new=$(git -C "$checkout" rev-parse --short "$tracking")
  if [ "$old" = "$new" ]; then
    echo "$default is already up to date with $tracking"
  elif ! err=$(git -C "$checkout" merge --ff-only -q "$tracking" 2>&1); then
    skipped "$default" "git refused the merge: $(printf '%s\n' "$err" | tr '\n' ' ')"
  else
    echo "fast-forwarded $default from $old to $new"
  fi
}
fast_forward
