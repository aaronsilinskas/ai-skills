#!/bin/sh
# Reads, proposes and writes a registry page's check key: the project's check
# command, or none when it has nothing to run. Run it from the home's root.
#
# Usage: sh check-key.sh --check <page>
#        sh check-key.sh --print <page> [<command>]
#        sh check-key.sh <page> [<command>]
#
# <page> is projects/<name>.md, or - for a page on stdin, such as the one
# `registry.sh page --print <dir>` proposes, for --check and --print. The
# page's path names the project's checkout, which is only read.
#
#   --check     "set: <value>" when the page sets check, which is never
#               rewritten; otherwise "missing", then one
#               "candidate: <command> (<where found>, ...)" line per
#               candidate, then "draft: check: <command>" for one candidate,
#               "draft: check: none" for none, and no draft line for several,
#               since choosing is the user's call
#   --print     the page as the write would leave it, so
#               `sh check-key.sh --print <page> | diff -u <page> -` is the
#               draft's diff
#   (none)      inserts "check: <command>" before the frontmatter's closing
#               ---, every other line kept, and prints "wrote: check:
#               <command> in <page>", or "already held: <page>" when the page
#               sets check; a page that changes while it runs is left as it
#               is, with "changed since read: <page>" and exit 1
#
# --print and the write take the command given, or else the draft; with
# several candidates and no command, they exit 1 with
# "check-key.sh: several candidates ..." on stderr and change nothing. A
# command that spans lines, or is empty, true or false once its matching
# quotes are stripped, which kaizen would read as no command or a boolean,
# exits 2 with "check-key.sh: check needs ..." on stderr.
#
# A page that parse_page can't read, or whose path is no git checkout's root,
# prints "finding: <page> ...", with "the page on stdin" for -, and makes
# --print and the write exit 1. A page file that doesn't exist exits 1 with
# "check-key.sh: no such page: <page>" on stderr, and a failed git ls-files
# in the checkout exits 1 with "check-key.sh: git ls-files failed in <dir>".
#
# Candidates: scripts/check.sh, as `bash scripts/check.sh`; each command a
# `run:` step of .github/workflows/ runs that tests, lints, formats or
# type-checks, leaving out a step that installs, sets up, builds, releases,
# deploys or publishes, a `defaults:` block's `run:`, a step run in a
# subfolder, and every step of a release, deploy or publish workflow; and the
# root's manifests: a check, test or lint script in package.json, a check,
# test or lint target in a Makefile or justfile, and pytest configured in
# pyproject.toml. One command found in several places is one candidate.

script_dir=$(cd "$(dirname "$0")" && pwd) || exit 1
. "$script_dir/lib.sh"

usage() {
  echo "usage: sh check-key.sh --check <page> | --print <page> [<command>] | <page> [<command>]" >&2
  exit 2
}

mode=write
case "${1-}" in --check | --print) mode=${1#--}; shift ;; esac
[ $# -ge 1 ] && [ -n "$1" ] || usage
page=$1
shift
if [ "$mode" = check ]; then
  [ $# -eq 0 ] || usage
else
  [ $# -le 1 ] || usage
fi
given=
if [ $# -eq 1 ]; then
  case $1 in *'
'*)
    echo "check-key.sh: check needs a command on one line" >&2
    exit 2
    ;;
  esac
  given=$(printf '%s' "$1" | sed 's/^[ 	]*//; s/[ 	]*$//')
  bare=$given
  case $bare in \"*\") bare=${bare#?} bare=${bare%?} ;; \'*\') bare=${bare#?} bare=${bare%?} ;; esac
  case $bare in '' | true | false)
    echo "check-key.sh: check needs a command other than '$bare'" >&2
    exit 2
    ;;
  esac
fi

tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
if [ "$page" = - ]; then
  [ "$mode" != write ] || usage
  cat >"$tmp/page"
elif [ -f "$page" ]; then
  cp "$page" "$tmp/page"
else
  echo "check-key.sh: no such page: $page" >&2
  exit 1
fi

# Prints the value of the readable page $1's check key as the page holds it,
# and fails when it sets none. A key is the text before a line's first colon,
# trimmed.
held() {
  awk '
    NR == 1 { next }
    $0 == "---" { exit }
    /^[ \t]*(#|$)/ { next }
    {
      k = $0; sub(/:.*/, "", k); gsub(/^[ \t]+|[ \t]+$/, "", k)
      if (k == "check") { v = substr($0, index($0, ":") + 1); gsub(/^[ \t]+|[ \t]+$/, "", v); print v; found = 1; exit }
    }
    END { exit !found }' "$1"
}

# The finding for a page this script can't read, then exit: 0 for --check,
# which reports it as a state, 1 otherwise.
finding() {
  if [ "$page" = - ]; then echo "finding: the page on stdin $*"; else echo "finding: $page $*"; fi
  [ "$mode" = check ] && exit 0
  exit 1
}

tab=$(printf '\t')
IFS=$tab read -r kind checkout_path rest <<EOF
$(parse_page "$tmp/page")
EOF
[ "$kind" = readable ] || finding "is unreadable: $checkout_path"

if value=$(held "$tmp/page"); then
  case $mode in
    check) echo "set: $value" ;;
    print) cat "$tmp/page" ;;
    write) echo "already held: $page" ;;
  esac
  exit 0
fi


# Each check candidate as `<command><TAB><where found>`.
candidates() {
  grep -qx 'scripts/check.sh' "$tmp/files" && printf 'bash scripts/check.sh\tscripts/check.sh\n'
  grep -E '^\.github/workflows/[^/]+\.ya?ml$' "$tmp/files" | while read -r f; do
    base=$(basename "$f" | tr 'A-Z' 'a-z')
    case $base in *release* | *deploy* | *publish*) continue ;; esac
    grep -iqE '^name:.*(release|deploy|publish)' "$dir/$f" && continue
    workflow_runs <"$dir/$f" | classify | while IFS= read -r cmd; do
      printf '%s\t%s\n' "$cmd" "$f"
    done
  done
  manifests
}

# Each command a workflow's steps run, one per line, from stdin; a step with a
# working-directory of its own, or under a defaults: block that sets one, is
# left out.
workflow_runs() {
  awk '
    function ind(s) { match(s, /^ */); return RLENGTH }
    function trim(s) { gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
    # A scalar value: the text inside its quotes, or else before its comment.
    function unquote(s,  q, p) {
      q = substr(s, 1, 1)
      if ((q == "\"" || q == "\047") && (p = index(substr(s, 2), q))) return substr(s, 2, p - 1)
      sub(/[ \t]+#.*$/, "", s)
      return s
    }
    function flush(  k, l, cmd) {
      if (instep && step_wd == "" && default_wd == "")
        for (k = 1; k <= n; k++) {
          l = trim(R[k])
          if (l == "" || l ~ /^#/) continue
          if (l ~ /\\$/) { cmd = cmd substr(l, 1, length(l) - 1) " "; continue }
          print cmd l
          cmd = ""
        }
      if (cmd != "") print cmd
      instep = 0; n = 0; step_wd = ""
    }
    { sub(/\r$/, "") }
    inblock && /^[ \t]*$/ { R[++n] = ""; next }
    inblock && ind($0) > blockind { R[++n] = $0; next }
    { inblock = 0 }
    /^[ \t]*(#|$)/ { next }
    {
      i = ind($0); line = substr($0, i + 1)
      if (instep && i <= itemind) flush()
      if (default_wd != "" && i < default_ind) default_wd = ""
      if (indefaults && i <= defind) indefaults = 0
      if (line ~ /^- /) {
        instep = 1; itemind = i; n = 0; step_wd = ""
        sub(/^- +/, "", line); i = itemind + 2
      }
      if (line ~ /^defaults:[ \t]*$/) { indefaults = 1; defind = i; next }
      if (indefaults) {
        if (line ~ /^working-directory:/) {
          v = unquote(trim(substr(line, 19)))
          if (v != "." && v != "./") { default_wd = v; default_ind = defind }
        }
        next
      }
      if (line ~ /^working-directory:/) {
        v = unquote(trim(substr(line, 19)))
        if (v != "." && v != "./") step_wd = v
      } else if (line ~ /^run:/ && instep) {
        v = trim(substr(line, 5))
        if (v ~ /^[|>][-+0-9]*$/) { inblock = 1; blockind = i }
        else if (v != "") R[++n] = unquote(v)
      }
    }
    END { flush() }'
}

# The commands from stdin that check the project, normalized.
classify() {
  awk '{
    c = $0; gsub(/[ \t]+/, " ", c); sub(/^ /, "", c); sub(/ $/, "", c)
    if (c ~ /^((ba)?sh )?(\.\/)?scripts\/check\.sh$/) c = "bash scripts/check.sh"
    l = tolower(c); gsub(/checkout/, "", l)
    if (l ~ /install|setup|set-up|build|release|deploy|publish|upload/) next
    if (l ~ /^(uv sync|npm ci|echo |export )/) next
    if (l ~ /(^|[^a-z0-9])(test|check|lint|ruff|mypy|eslint|prettier|tsc|flake8|pylint|pyright|clippy|vet|fmt|format|pre-commit|shellcheck|pytest|vitest|jest|unittest|tox|nox)/) print c
  }'
}

# The check candidates in the checkout's root manifests.
manifests() {
  root_has() { grep -qx "$1" "$tmp/files"; }
  if root_has package.json; then
    run="npm run"
    root_has pnpm-lock.yaml && run="pnpm run"
    root_has yarn.lock && run=yarn
    { root_has bun.lock || root_has bun.lockb; } && run="bun run"
    awk '
      /"scripts"[ \t]*:[ \t]*\{/ { ins = 1; sub(/.*"scripts"[ \t]*:[ \t]*\{/, "") }
      ins {
        while (match($0, /"(check|test|lint)"[ \t]*:[ \t]*"([^"\\]|\\.)*"/)) {
          kv = substr($0, RSTART, RLENGTH)
          $0 = substr($0, RSTART + RLENGTH)
          if (kv ~ /no test specified/) continue
          k = kv; sub(/^"/, "", k); sub(/".*/, "", k)
          print k
        }
        if ($0 ~ /\}/) ins = 0
      }' "$dir/package.json" | while read -r k; do
      printf '%s %s\tpackage.json\n' "$run" "$k"
    done
  fi
  for m in Makefile makefile GNUmakefile justfile Justfile .justfile; do
    root_has "$m" || continue
    tool=make
    case $m in *ustfile) tool=just ;; esac
    grep -E '^(check|test|lint)([ \t][^:=]*)?:([^=]|$)' "$dir/$m" | sed 's/[ 	:].*//' | sort -u | while read -r t; do
      printf '%s %s\t%s\n' "$tool" "$t" "$m"
    done
  done
  if root_has pyproject.toml && grep -q '^\[tool\.pytest' "$dir/pyproject.toml"; then
    if root_has uv.lock; then
      printf 'uv run pytest\tpyproject.toml\n'
    else
      printf 'pytest\tpyproject.toml\n'
    fi
  fi
}

draft=$given
if [ -z "$given" ] || [ "$mode" = check ]; then
  dir=$(expand_tilde "$checkout_path")
  real=$( (cd "$dir" 2>/dev/null && pwd -P))
  top=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)
  [ -n "$top" ] && top=$(cd "$top" && pwd -P)
  if [ -z "$real" ] || [ "$real" != "$top" ]; then
    finding "names $checkout_path, which is not a git checkout's root: fix the page or clone the project"
  fi
  git -C "$dir" ls-files >"$tmp/files" || {
    echo "check-key.sh: git ls-files failed in $dir" >&2
    exit 1
  }
  candidates | awk -F '\t' '
    !($1 in where) { order[++n] = $1; where[$1] = $2; next }
    index(", " where[$1] ", ", ", " $2 ", ") == 0 { where[$1] = where[$1] ", " $2 }
    END { for (k = 1; k <= n; k++) print "candidate: " order[k] " (" where[order[k]] ")" }' >"$tmp/candidates"
  case $(wc -l <"$tmp/candidates" | tr -d ' ') in
    0) draft=none ;;
    1) draft=$(sed 's/^candidate: //; s/ ([^(]*)$//' "$tmp/candidates") ;;
    *) draft= ;;
  esac
fi

if [ "$mode" = check ]; then
  echo missing
  cat "$tmp/candidates"
  [ -z "$draft" ] || echo "draft: check: $draft"
  exit 0
fi
if [ -z "$draft" ]; then
  echo "check-key.sh: several candidates for $page; pass the chosen command" >&2
  exit 1
fi

ADD="check: $draft" awk 'NR > 1 && !done && $0 == "---" { print ENVIRON["ADD"]; done = 1 } { print }' "$tmp/page" >"$tmp/new" || exit 1
if [ "$mode" = print ]; then
  cat "$tmp/new"
elif ! cmp -s "$page" "$tmp/page"; then
  echo "changed since read: $page"
  exit 1
else
  cat "$tmp/new" >"$page" && echo "wrote: check: $draft in $page"
fi
