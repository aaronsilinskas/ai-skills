# Shared by integrate.sh and finish.sh, which source it from their own folder:
#   . "$(dirname "$0")/lib.sh"

# Prints "refused: <kind>: <what>" and the fix to stderr, then exits 1.
# A refusal comes before any change, or names what is left as it was.
refuse() {
  printf 'refused: %s: %s\n  fix: %s\n' "$1" "$2" "$3" >&2
  exit 1
}

# Runs a mutating step; when it fails, says so and exits 1.
step() {
  if ! "$@"; then
    printf 'error: "%s" failed; the steps printed above are done, the rest are not\n' "$*" >&2
    exit 1
  fi
}

# Prints the main checkout of the repo that holds the folder $1.
main_checkout() {
  _lib_common=$(git -C "$1" rev-parse --path-format=absolute --git-common-dir) || return 1
  dirname "$_lib_common"
}

# Sets worktree, checkout and branch from the ticket worktree folder $1, or
# refuses one that is the main checkout or is not on a branch.
ticket_worktree() {
  worktree=$(cd "$1" && pwd) || exit 1
  checkout=$(main_checkout "$worktree") || exit 1
  [ "$(cd "$worktree" && pwd -P)" != "$(cd "$checkout" && pwd -P)" ] ||
    refuse "not a worktree" "$worktree is the main checkout" "pass a ticket worktree"
  # shellcheck disable=SC2034  # the scripts that source this file read it
  branch=$(git -C "$worktree" symbolic-ref --quiet --short HEAD) ||
    refuse "no branch" "$worktree is not on a branch" "pass a ticket worktree on its ticket branch"
}

# Refuses while the worktree has uncommitted changes, listing them; $1 is the fix.
refuse_uncommitted() {
  _lib_status=$(git -C "$worktree" status --porcelain) || exit 1
  [ -z "$_lib_status" ] || refuse "uncommitted changes" "$worktree has uncommitted changes:
$_lib_status" "$1"
  echo "worktree is clean"
}

# Refuses while the shared pre-commit hook of main checkout $1 runs from an
# interpreter inside worktree $2, which the caller is about to remove: every
# worktree shares one hook, and once its interpreter is gone, every commit
# fails.
refuse_hook_inside() {
  _lib_hook=$(git -C "$1" rev-parse --path-format=absolute --git-common-dir)/hooks/pre-commit
  [ -f "$_lib_hook" ] || return 0
  _lib_python=$(sed -n 's/^INSTALL_PYTHON=//p' "$_lib_hook" | head -n 1)
  _lib_python=${_lib_python#\'}
  _lib_python=${_lib_python%\'}
  [ -n "$_lib_python" ] || return 0
  _lib_real=$(cd "$2" && pwd -P)
  _lib_bin=$(cd "$(dirname "$_lib_python")" 2>/dev/null && pwd -P) || _lib_bin=
  case "$_lib_python" in
    "$2"/* | "$_lib_real"/*) ;;
    *)
      case "$_lib_bin/" in
        "$_lib_real"/*) ;;
        *) return 0 ;;
      esac
      ;;
  esac
  refuse "pre-commit hook" \
    "the shared hook $_lib_hook runs from $_lib_python, inside the worktree to remove, so every commit would fail once it is gone" \
    "reinstall the hook from the main checkout's environment (such as \`cd $1 && uv run pre-commit install\`), then rerun"
}
