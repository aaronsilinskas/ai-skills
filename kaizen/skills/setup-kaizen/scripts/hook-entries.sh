#!/bin/sh
#
# hook-entries.sh: lists the hook entries in seeds/hook-entries.yaml that the
# home's pre-commit config lacks. Run it from the home's root:
#
#   sh <skill base directory>/scripts/hook-entries.sh
#
# It reads .pre-commit-config.yaml, or the config named as its one argument.
# An entry is present when the config holds its `entry: kaizen hook <command>`
# line, whatever its id, name, quotes or place. It prints `absent: <config>`
# when there is no config, then one `missing: <id> (kaizen hook <command>)`
# line per entry the config lacks, and exits 1; it prints `ok` when the config
# holds every entry.

if [ "$#" -gt 1 ]; then
  echo "usage: hook-entries.sh [<pre-commit config>]" >&2
  exit 2
fi
config=${1:-.pre-commit-config.yaml}
seed=$(cd "$(dirname "$0")/../seeds" && pwd)/hook-entries.yaml || exit 2
held=$config
if [ ! -f "$config" ]; then
  echo "absent: $config"
  held=/dev/null
fi
awk '
  function value(s) {
    sub(/^[ \t]*(-[ \t]+)?entry:[ \t]*/, "", s)
    sub(/[ \t]+#.*$/, "", s)
    gsub(/^["\047]|["\047][ \t]*$/, "", s)
    sub(/[ \t]+$/, "", s)
    return s
  }
  FNR == NR && /^[ \t]*(-[ \t]+)?id:/ { id = $0; sub(/^[ \t]*(-[ \t]+)?id:[ \t]*/, "", id) }
  FNR == NR && /^[ \t]*(-[ \t]+)?entry:/ { ids[++n] = id; want[n] = value($0); next }
  FNR != NR && /^[ \t]*(-[ \t]+)?entry:/ { have[value($0)] = 1 }
  END {
    for (k = 1; k <= n; k++)
      if (!(want[k] in have)) { print "missing: " ids[k] " (" want[k] ")"; rc = 1 }
    if (!rc) print "ok"
    exit rc
  }' "$seed" "$held"
