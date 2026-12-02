#!/bin/sh
#
# stand-apart.sh: setup-kaizen's step 1 refusal. Run it from the repo's root:
#
#   sh <skill base directory>/scripts/stand-apart.sh
#
# It refuses a repo that would not stand apart as a home: one inside another
# home (a kaizen.toml in a directory above the root), or one whose KAIZEN_HOME
# names another root. It prints one `refused:` line and one `fix:` line per
# refusal, never the other root's path, and nothing when neither refuses. It
# exits non-zero on a refusal.

root=$(git rev-parse --show-toplevel) || exit 2
root=$(cd "$root" && pwd -P) || exit 2
rc=0

d=$(dirname "$root")
while :; do
  if [ -f "$d/kaizen.toml" ]; then
    echo "refused: this repo sits inside another home"
    echo "fix: make the home in a repo outside every home"
    rc=1
    break
  fi
  [ "$d" = / ] && break
  d=$(dirname "$d")
done

if [ -n "${KAIZEN_HOME:-}" ]; then
  case $KAIZEN_HOME in
    \~) named=$HOME ;;
    \~/*) named=$HOME/${KAIZEN_HOME#\~/} ;;
    *) named=$KAIZEN_HOME ;;
  esac
  named=$(cd "$named" 2>/dev/null && pwd -P)
  if [ "$named" != "$root" ]; then
    echo "refused: KAIZEN_HOME names a root other than this repo"
    echo "fix: unset KAIZEN_HOME at its source, then run setup-kaizen again: remove its export from your shell profile, or, when this session started in another home whose settings set it, start a fresh session in this repo"
    rc=1
  fi
fi

exit "$rc"
