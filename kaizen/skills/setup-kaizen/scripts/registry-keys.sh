#!/bin/sh
#
# registry-keys.sh: checks, prints or writes the `check` and `code_paths` keys
# of one registry page. Run it from the home's root, naming the page:
#
#   sh <skill base directory>/scripts/registry-keys.sh check projects/<page>.md
#   sh <skill base directory>/scripts/registry-keys.sh print projects/<page>.md [<line>...]
#   sh <skill base directory>/scripts/registry-keys.sh write projects/<page>.md [<line>...]
#
# check prints `in step` when the page sets both keys. Otherwise it prints
# `check: set|missing` and `code_paths: set|missing`, then what the page's
# checkout (its `path`, ~ expanded) holds for each missing key:
#
#   candidate: <command> (<where found>, ...)   one line per check candidate
#   kept: <dir>/ (<group>)                      a top-level folder that runs or ships
#   dropped: <dir>/ (docs and agent files)      one that doesn't
#   draft: check: <command>                     one candidate, or `none` for no candidate
#   draft: code_paths: <dir>/, ...              the kept folders, or `,` for none
#
# Several candidates get no `draft: check:` line: choosing is the user's call.
# A page with no frontmatter or no path, or whose path is no checkout's root,
# prints a `finding:` line and exits 2. check exits 1 when the page needs a
# write.
#
# Check candidates: scripts/check.sh, as `bash scripts/check.sh`; each command
# a `run:` step of .github/workflows/ runs that tests, lints, formats or
# type-checks, leaving out a step that installs, sets up, builds, releases,
# deploys or publishes, a `defaults:` block's `run:`, a step run in a
# subfolder, and every step of a release, deploy or publish workflow; and the
# root's manifests: a check, test or lint script in package.json, a check, test
# or lint target in a Makefile or justfile, and pytest configured in
# pyproject.toml. One command found in several places is one candidate.
#
# Code paths: the checkout's top-level tracked folders. Kept: skills/,
# plugins/, a manifest folder such as .claude-plugin/, and code and scripts:
# .github/ and every folder not dropped. Dropped: docs/, projects/, wiki/,
# .claude/, .agents/ and every other folder holding Markdown or plain text
# with nothing beside it but images.
#
# print prints the whole page as write would leave it, so
# `print ... | diff -u <page> -` shows the draft. write inserts the lines
# before the frontmatter's closing `---`, every other line kept, through any
# link, and prints `written:` or `in step:`. Both take the draft lines, or the
# lines given, each `check: <value>` or `code_paths: <value>`, and leave out
# a line whose key the page already sets, so a rerun never rewrites one.

usage() {
  echo "usage: registry-keys.sh check|print|write <page> [check: <command>] [code_paths: <paths>]" >&2
  exit 2
}
[ "$#" -ge 2 ] || usage
mode=$1 page=$2
shift 2
case $mode in
check) [ "$#" -eq 0 ] || usage ;;
print | write) ;;
*)
  echo "registry-keys.sh: unknown mode: $mode" >&2
  exit 2
  ;;
esac
if [ ! -f "$page" ]; then
  echo "registry-keys.sh: no such page: $page" >&2
  exit 2
fi

# The frontmatter's lines, or exit 1 when the page has no frontmatter block.
frontmatter() {
  awk 'NR == 1 && $0 != "---" { exit 1 }
    NR > 1 && $0 == "---" { done = 1; exit }
    NR > 1 { print }
    END { exit !done }' "$page"
}
# Whether the frontmatter sets key $1, as kaizen reads a key: the text before
# the line's first colon, trimmed.
has() {
  frontmatter | awk -v key="$1" '
    /^[ \t]*(#|$)/ { next }
    { k = $0; sub(/:.*/, "", k); gsub(/^[ \t]+|[ \t]+$/, "", k); if (k == key) found = 1 }
    END { exit !found }'
}
# A value for key $1 as kaizen would accept it: non-empty, quotes aside, and
# not true or false, which kaizen reads as a boolean.
valid() {
  v=$(printf '%s' "$2" | sed 's/^[ 	]*//; s/[ 	]*$//')
  case $v in \"*\") v=${v#?} v=${v%?} ;; \'*\') v=${v#?} v=${v%?} ;; esac
  case $v in '' | true | false)
    echo "registry-keys.sh: $1 needs a value other than '$v'" >&2
    return 1
    ;;
  esac
}

if ! frontmatter >/dev/null; then
  echo "finding: $page has no frontmatter block; run /setup-home"
  exit 2
fi
need_check= need_paths=
has check || need_check=1
has code_paths || need_paths=1

# The lines given, checked, with each key the page already sets left out.
given= given_check= given_paths=
for line do
  key=${line%%:*} value=${line#*:}
  case $line in *:*) ;; *) key= ;; esac
  case $key in
  check | code_paths) valid "$key" "$value" || exit 2 ;;
  *)
    echo "registry-keys.sh: not a check: or code_paths: line: $line" >&2
    exit 2
    ;;
  esac
  given=1
  value=$(printf '%s' "$value" | sed 's/^[ 	]*//')
  if [ "$key" = check ]; then given_check=$value; else given_paths=$value; fi
done

discover=
[ -z "$given" ] && [ -n "$need_check$need_paths" ] && discover=1
if [ "$mode" = check ] && [ -z "$need_check$need_paths" ]; then
  echo "in step"
  exit 0
fi

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT

if [ -n "$discover" ]; then
  checkout_path=$(frontmatter | sed -n 's/^[ 	]*path[ 	]*:[ 	]*//p' | sed -n 1p | sed 's/[ 	]*$//')
  case $checkout_path in \"*\" | \'*\') checkout_path=$(printf '%s' "$checkout_path" | sed 's/^.//; s/.$//') ;; esac
  if [ -z "$checkout_path" ]; then
    echo "finding: $page has no path; run /setup-home"
    exit 2
  fi
  case $checkout_path in
  \~) dir=$HOME ;;
  \~/*) dir=$HOME/${checkout_path#\~/} ;;
  *) dir=$checkout_path ;;
  esac
  real=$(cd "$dir" 2>/dev/null && pwd -P)
  top=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)
  [ -n "$top" ] && top=$(cd "$top" && pwd -P)
  if [ -z "$real" ] || [ "$real" != "$top" ]; then
    echo "finding: $page's path $checkout_path is not a git checkout's root: fix the page or clone the project"
    exit 2
  fi
  git -C "$dir" ls-files >"$tmp/files" || exit 2
fi

# Each check candidate as `<command><TAB><where found>`, then one line per
# command, its places joined.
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
      if (instep && swd == "" && dwd == "")
        for (k = 1; k <= n; k++) {
          l = trim(R[k])
          if (l == "" || l ~ /^#/) continue
          if (l ~ /\\$/) { cmd = cmd substr(l, 1, length(l) - 1) " "; continue }
          print cmd l
          cmd = ""
        }
      if (cmd != "") print cmd
      instep = 0; n = 0; swd = ""
    }
    { sub(/\r$/, "") }
    inblock && /^[ \t]*$/ { R[++n] = ""; next }
    inblock && ind($0) > blockind { R[++n] = $0; next }
    { inblock = 0 }
    /^[ \t]*(#|$)/ { next }
    {
      i = ind($0); line = substr($0, i + 1)
      if (instep && i <= itemind) flush()
      if (dwd != "" && i < dscope) dwd = ""
      if (indefaults && i <= defind) indefaults = 0
      if (line ~ /^- /) {
        instep = 1; itemind = i; n = 0; swd = ""
        sub(/^- +/, "", line); i = itemind + 2
      }
      if (line ~ /^defaults:[ \t]*$/) { indefaults = 1; defind = i; next }
      if (indefaults) {
        if (line ~ /^working-directory:/) {
          v = unquote(trim(substr(line, 19)))
          if (v != "." && v != "./") { dwd = v; dscope = defind }
        }
        next
      }
      if (line ~ /^working-directory:/) {
        v = unquote(trim(substr(line, 19)))
        if (v != "." && v != "./") swd = v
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

# Each top-level tracked folder as `kept: <dir>/ (<group>)` or
# `dropped: <dir>/ (docs and agent files)`.
code_paths() {
  sed -n 's#/.*#/#p' "$tmp/files" | sort -u | while read -r d; do
    case $d in
    docs/ | projects/ | wiki/ | .claude/ | .agents/) echo "dropped: $d (docs and agent files)" ;;
    skills/) echo "kept: $d (skills)" ;;
    plugins/) echo "kept: $d (plugins)" ;;
    .*-plugin/) echo "kept: $d (manifests)" ;;
    .github/ | scripts/ | src/ | tests/ | test/ | lib/ | bin/) echo "kept: $d (code and scripts)" ;;
    *)
      if awk -v d="$d" 'index($0, d) == 1 {
          f = tolower($0)
          if (f ~ /\.(md|markdown|txt|rst|adoc)$/) docs = 1
          else if (f !~ /\.(png|jpe?g|gif|svg|webp|ico)$/) code = 1
        }
        END { exit !(docs && !code) }' "$tmp/files"; then
        echo "dropped: $d (docs and agent files)"
      else
        echo "kept: $d (code and scripts)"
      fi
      ;;
    esac
  done
}

draft_check= draft_paths=
if [ -n "$discover" ]; then
  if [ -n "$need_check" ]; then
    candidates | awk -F '\t' '
      !($1 in where) { order[++n] = $1; where[$1] = $2; next }
      index(", " where[$1] ", ", ", " $2 ", ") == 0 { where[$1] = where[$1] ", " $2 }
      END { for (k = 1; k <= n; k++) print "candidate: " order[k] " (" where[order[k]] ")" }' >"$tmp/candidates"
    count=$(wc -l <"$tmp/candidates" | tr -d ' ')
    case $count in
    0) draft_check=none ;;
    1) draft_check=$(sed 's/^candidate: //; s/ ([^(]*)$//' "$tmp/candidates") ;;
    esac
  fi
  if [ -n "$need_paths" ]; then
    code_paths >"$tmp/paths"
    draft_paths=$(sed -n 's/^kept: \([^ ]*\) .*/\1/p' "$tmp/paths" | awk '{ printf "%s%s", (NR > 1 ? ", " : ""), $0 } END { if (!NR) printf "," }')
  fi
else
  draft_check=$given_check draft_paths=$given_paths
fi
[ -n "$need_check" ] || draft_check=
[ -n "$need_paths" ] || draft_paths=

if [ "$mode" = check ]; then
  if [ -n "$need_check" ]; then echo "check: missing"; else echo "check: set"; fi
  [ -n "$need_check" ] && cat "$tmp/candidates"
  if [ -n "$need_paths" ]; then echo "code_paths: missing"; else echo "code_paths: set"; fi
  [ -n "$need_paths" ] && cat "$tmp/paths"
  [ -n "$draft_check" ] && echo "draft: check: $draft_check"
  [ -n "$draft_paths" ] && echo "draft: code_paths: $draft_paths"
  exit 1
fi

add=
[ -n "$draft_check" ] && add="check: $draft_check"
[ -n "$draft_paths" ] && add="${add:+$add
}code_paths: $draft_paths"
ADD=$add awk 'NR > 1 && !done && /^---$/ { if (ENVIRON["ADD"] != "") print ENVIRON["ADD"]; done = 1 } { print }' "$page" >"$tmp/page" || exit 2
if [ "$mode" = print ]; then
  cat "$tmp/page"
elif cmp -s "$tmp/page" "$page"; then
  echo "in step: $page"
else
  cat "$tmp/page" >"$page" && echo "written: $page" || exit 2
fi
