#!/bin/sh
#
# marker.sh: checks, prints or writes the home marker, kaizen.toml at the
# home's root. Run it from anywhere in the home's repo, naming the GitHub repo
# the prerequisites check printed:
#
#   sh <skill base directory>/scripts/marker.sh check <owner>/<repo>
#   sh <skill base directory>/scripts/marker.sh print <owner>/<repo>
#   sh <skill base directory>/scripts/marker.sh write <owner>/<repo>
#
# A new marker is seeds/home-marker.toml with <owner>/<repo> replaced by the
# home's GitHub repo and <home path> by the home path, both escaped for a TOML
# string. The home path is the root from git, written from ~ when it is under
# $HOME.
#
# A marker that exists is the home's, whatever it holds, but for the stale
# keys: the ones kaizen no longer reads, `registry`, `pr_footer` and
# `auto_merge_comment_only` before the first table, and each `[workflow_labels]`
# or `[[workflow_labels]]` table, or a `workflow_labels` key before the first
# table. `synced_version` is no stale key.
#
# check prints `missing` (and exits 1) when kaizen.toml is absent; for a marker
# that exists it prints one `stale: <key>` line per stale key (and exits 1), or
# `in step`. print prints what write would leave: the new marker, or the
# marker without its stale keys, so `print ... | diff -u kaizen.toml -` shows
# the removal. write writes the new marker while kaizen.toml is absent, or
# removes the stale keys, every other line kept, and prints `written:` or
# `in step:`.

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 2 ]; then
  echo "usage: marker.sh check|print|write <owner>/<repo>" >&2
  exit 2
fi
mode=$1 repo=$2
need_mode marker.sh "$mode" check print write
case $repo in ?*/?*) ok=1 ;; *) ok= ;; esac
case $repo in */*/* | *[!A-Za-z0-9_./-]*) ok= ;; esac
if [ -z "$ok" ]; then
  echo "marker.sh: not owner/repo: $repo" >&2
  exit 2
fi
root=$(home_root) || exit 2
marker=$root/kaizen.toml

toml() {
  printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'
}

new_marker() {
  fill '<owner>/<repo>' "$(toml "$repo")" <"$seeds_dir/home-marker.toml" |
    fill '<home path>' "$(toml "$(home_path "$root")")"
}

# The marker's lines, each prefixed `keep<TAB>` or `stale:<key><TAB>`. A stale
# key's value may run over several lines, as an array does, until its
# brackets close.
classify() {
  awk '
    function header(s) { return s ~ /^[ \t]*\[/ }
    function name(s) { sub(/^[ \t]*\[+[ \t]*/, "", s); sub(/[ \t]*\].*$/, "", s); return s }
    function depth(s,  t) { t = s; sub(/[ \t]+#.*$/, "", t); return gsub(/\[/, "[", t) - gsub(/\]/, "]", t) }
    open > 0 { open += depth($0); print "stale:" key "\t" $0; next }
    header($0) {
      intable = 1
      table = name($0)
      if (table == "workflow_labels") { print "stale:workflow_labels\t" $0; next }
    }
    intable && table == "workflow_labels" { print "stale:workflow_labels\t" $0; next }
    !intable && /^[ \t]*(registry|pr_footer|auto_merge_comment_only|workflow_labels)[ \t]*=/ {
      key = $0; sub(/^[ \t]*/, "", key); sub(/[ \t]*=.*/, "", key)
      v = $0; sub(/^[^=]*=/, "", v)
      open = depth(v)
      print "stale:" key "\t" $0
      next
    }
    { print "keep\t" $0 }' "$marker"
}

stale_keys() {
  classify | awk -F '\t' '$1 != "keep" && !seen[$1]++ { print substr($1, 7) }'
}

kept_lines() {
  classify | awk -F '\t' '$1 == "keep" { print substr($0, 6) }'
}

if [ ! -f "$marker" ]; then
  case $mode in
  check)
    echo missing
    exit 1
    ;;
  print) new_marker ;;
  write)
    tmp=$(mktemp) || exit 2
    trap 'rm -f "$tmp"' EXIT
    new_marker >"$tmp" || exit 2
    write_draft "$tmp" "$marker" kaizen.toml
    ;;
  esac
  exit
fi

stale=$(stale_keys)
case $mode in
check)
  if [ -z "$stale" ]; then
    echo "in step"
  else
    printf '%s\n' "$stale" | sed 's/^/stale: /'
    exit 1
  fi
  ;;
print)
  if [ -z "$stale" ]; then cat "$marker"; else kept_lines; fi
  ;;
write)
  if [ -z "$stale" ]; then
    echo "in step: kaizen.toml"
    exit 0
  fi
  tmp=$(mktemp) || exit 2
  trap 'rm -f "$tmp"' EXIT
  kept_lines >"$tmp" || exit 2
  write_draft "$tmp" "$marker" kaizen.toml
  ;;
esac
