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
#
# allow adds a leak check match to the marker's `leak.allow`, for the leak
# check's Allow fix:
#
#   sh <skill base directory>/scripts/marker.sh allow print <match>
#   sh <skill base directory>/scripts/marker.sh allow write <match>
#
# A match that is a path, starting with / or ~, is written from ~ when it is
# under $HOME, and refused (exit 2, a `refused:` line, nothing written) when it
# is the home's root or a folder above it, which kaizen refuses. Any other
# match, such as an owner/repo, is written as given. The entry is appended to
# the `allow` array of the `[leak]` table, in the array's own layout, or as a
# new `allow` line when the table has none; every other line is kept.
# allow print prints the marker as allow write would leave it, so
# `allow print <match> | diff -u kaizen.toml -` shows the draft; allow write
# writes it and prints `written:`, or `in step:` when the array already holds
# the entry.

. "$(dirname "$0")/lib.sh"

if [ "$1" = allow ]; then
  if [ "$#" -ne 3 ]; then
    echo "usage: marker.sh allow print|write <match>" >&2
    exit 2
  fi
  mode=$2 match=$3
  need_mode "marker.sh allow" "$mode" print write
  root=$(home_root) || exit 2
  marker=$root/kaizen.toml
  if [ ! -f "$marker" ]; then
    echo "marker.sh: no kaizen.toml at the home's root" >&2
    exit 2
  fi
  case $match in
  /* | \~ | \~/*)
    path=$(expand_tilde "$match")
    bare=$(printf '%s\n' "$path" | sed 's#\(.\)/*$#\1#')
    real=$(real_dir "$root")
    for r in "$root" "$real"; do
      case $r/ in
      "$bare"/* | "${bare%/}"/*)
        echo "refused: $match is the home's root or a folder above it; allow the narrowest path that covers the match"
        exit 2
        ;;
      esac
    done
    entry=$(home_path "$path")
    ;;
  *) entry=$match ;;
  esac
  tmp=$(mktemp) || exit 2
  trap 'rm -f "$tmp"' EXIT
  ENTRY=$(printf '%s' "$entry" | sed 's/\\/\\\\/g; s/"/\\"/g') awk '
    function ind(s) { match(s, /^[ \t]*/); return substr(s, 1, RLENGTH) }
    function header(s) { return s ~ /^[ \t]*\[/ }
    { L[++n] = $0 }
    END {
      val = ENVIRON["ENTRY"]
      for (k = 1; k <= n; k++) if (L[k] ~ /^[ \t]*\[[ \t]*leak[ \t]*\][ \t]*(#.*)?\r?$/) { leak = k; break }
      if (!leak) {
        for (k = 1; k <= n; k++) print L[k]
        if (n && L[n] !~ /^[ \t]*$/) print ""
        print "[leak]"
        print "allow = [\"" val "\"]"
        exit
      }
      for (end = leak + 1; end <= n && !header(L[end]); end++) ;
      for (k = leak + 1; k < end; k++) if (L[k] ~ /^[ \t]*allow[ \t]*=/) { a = k; break }
      if (!a) {
        for (last = end - 1; last > leak && L[last] ~ /^[ \t]*\r?$/; last--) ;
        for (k = 1; k <= n; k++) {
          print L[k]
          if (k == last) print "allow = [\"" val "\"]"
        }
        exit
      }
      # Scan the array from its [ to its closing ], across lines.
      line = a; pos = index(L[a], "=") + 1; depth = 0; instr = ""; count = 0; trail = 0
      while (line <= n) {
        s = L[line]
        for (; pos <= length(s); pos++) {
          c = substr(s, pos, 1)
          if (instr != "") {
            if (instr == "\"" && c == "\\") { raw = raw c substr(s, pos + 1, 1); pos++; continue }
            if (c == instr) {
              instr = ""
              if (depth == 1) { count++; have[raw] = 1; el = line; ep = pos; trail = 0 }
              continue
            }
            raw = raw c
            continue
          }
          if (c == "#") break
          if (c == "\"" || c == "\047") { instr = c; raw = ""; continue }
          if (c == "[") { if (++depth == 1) { ol = line; op = pos } continue }
          if (c == "]") { if (--depth == 0) { cl = line; cp = pos; break } continue }
          if (c == "," && depth == 1) trail = 1
        }
        if (cl) break
        line++; pos = 1
      }
      if (!cl) exit 3
      if (val in have) exit 4
      if (cl == (count ? el : ol)) {
        ins = !count ? "\"" val "\"" : trail ? " \"" val "\"" : ", \"" val "\""
        L[cl] = substr(L[cl], 1, cp - 1) ins substr(L[cl], cp)
        newline = 0
      } else {
        if (count && !trail) L[el] = substr(L[el], 1, ep) "," substr(L[el], ep + 1)
        newline = (count ? ind(L[el]) : ind(L[cl]) "  ") "\"" val "\"" (trail ? "," : "")
      }
      for (k = 1; k <= n; k++) {
        if (newline != 0 && k == cl) print newline
        print L[k]
      }
    }' "$marker" >"$tmp"
  rc=$?
  case $rc in
  0) ;;
  4)
    [ "$mode" = print ] && cat "$marker"
    [ "$mode" = write ] && echo "in step: kaizen.toml"
    exit 0
    ;;
  3)
    echo "finding: kaizen.toml's leak.allow is not a closed array; add the entry by hand"
    exit 2
    ;;
  *) exit 2 ;;
  esac
  case $mode in
  print) cat "$tmp" ;;
  write) write_draft "$tmp" "$marker" kaizen.toml ;;
  esac
  exit
fi

if [ "$#" -ne 2 ]; then
  echo "usage: marker.sh check|print|write <owner>/<repo> | marker.sh allow print|write <match>" >&2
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
