#!/bin/sh
#
# scan.sh: setup mode's scan. Shows a project's tracked paths sorted into the
# risk levels, and drafts, prints or writes the page's `code_paths` key when
# it is missing. Run it from the home's root, naming the page:
#
#   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" check projects/<page>.md
#   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" print projects/<page>.md ["code_paths: <paths>"]
#   sh "${CLAUDE_SKILL_DIR}/scripts/scan.sh" write projects/<page>.md ["code_paths: <paths>"]
#
# check reads the page's checkout, its `path` (~ expanded), and writes
# nothing. It prints `code_paths: set: <value>`, or `code_paths: missing`
# followed by:
#
#   kept: <dir>/ (<group>)                  a top-level folder that runs or ships
#   dropped: <dir>/ (docs and agent files)  one that doesn't
#   draft: code_paths: <dir>/, ...          the kept folders, or `,` for none
#
# Then `sorted by: the page` or `sorted by: the draft`, and one line per
# top-level folder (`<dir>/`) or root file, docs only first:
#
#   <level>: <entry> (<n> files)            every tracked file under it at that level
#   <level>: <entry> (<n> of <m> files)     some of them, when an entry splits
#
# A page with no code_paths puts every PR at everything else until it gets
# one; the draft's sorting shows what the key would give.
#
# Draft rules, for the checkout's top-level tracked folders. Kept: skills/,
# plugins/, a manifest folder such as .claude-plugin/, and code and scripts:
# .github/ and every folder not dropped. Dropped: docs/, projects/, wiki/,
# .claude/, .agents/ and every other folder holding Markdown or plain text
# with nothing beside it but images.
#
# check exits 0 when the page sets code_paths and 1 when it needs a write.
# A page with no frontmatter or no path, or whose path is no checkout's root,
# prints a `finding:` line and exits 2.
#
# print prints the whole page as write would leave it, so
# `print ... | diff -u <page> -` shows the draft. write inserts the line before
# the frontmatter's closing `---`, every other line kept, through any link,
# and prints `written: <page>` or `in step: <page>`. Both take the draft, or
# the `code_paths: <paths>` line given, and add nothing when the page already
# sets code_paths, so a rerun never rewrites it.

. "$(dirname "$0")/lib.sh"

usage() {
  echo "usage: scan.sh check <page> | print|write <page> [\"code_paths: <paths>\"]" >&2
  exit 2
}
[ "$#" -ge 2 ] || usage
mode=$1 page=$2
shift 2
case $mode in
check) [ "$#" -eq 0 ] || usage ;;
print | write) [ "$#" -le 1 ] || usage ;;
*) usage ;;
esac
if [ ! -f "$page" ]; then
  echo "scan.sh: no such page: $page" >&2
  exit 2
fi
if ! frontmatter "$page" >/dev/null; then
  echo "finding: $page has no frontmatter block; run /setup-home"
  exit 2
fi

given=
if [ "$#" -eq 1 ]; then
  case $1 in
  code_paths:*) given=$(printf '%s' "${1#code_paths:}" | sed 's/^[[:blank:]]*//; s/[[:blank:]]*$//') ;;
  *)
    echo "scan.sh: not a code_paths: line: $1" >&2
    exit 2
    ;;
  esac
  case $given in '' | true | false)
    echo "scan.sh: code_paths needs a value other than '$given'; use , for no code" >&2
    exit 2
    ;;
  esac
  if printf '%s\n' "$given" | tr ',' '\n' | sed 's/^[[:blank:]]*//' | grep -qE '^(/|\./)|(^|/)\.\.(/|$)'; then
    echo "scan.sh: code_paths entries are relative to the repo's root, with no /, ./ or .. at the start: $given" >&2
    exit 2
  fi
fi
need=
has_key "$page" code_paths || need=1

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
trap 'exit 2' INT TERM

# The checkout's tracked files, in $tmp/files.
read_checkout() {
  checkout_path=$(page_key "$page" path | sed 's#\(.\)/*$#\1#')
  if [ -z "$checkout_path" ]; then
    echo "finding: $page has no path; run /setup-home"
    exit 2
  fi
  dir=$(expand_tilde "$checkout_path")
  real=$(CDPATH= cd -- "$dir" 2>/dev/null && pwd -P)
  top=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)
  [ -n "$top" ] && top=$(CDPATH= cd -- "$top" && pwd -P)
  if [ -z "$real" ] || [ "$real" != "$top" ]; then
    echo "finding: $page's path $checkout_path is not a git checkout's root: fix the page or clone the project"
    exit 2
  fi
  git -C "$dir" -c core.quotePath=false ls-files >"$tmp/tracked" || exit 2
  LC_ALL=C sort "$tmp/tracked" >"$tmp/files" || exit 2
}

# Each top-level tracked folder as `kept: <dir>/ (<group>)` or
# `dropped: <dir>/ (docs and agent files)`.
draft_rules() {
  sed -n 's#/.*#/#p' "$tmp/files" | LC_ALL=C sort -u | while read -r d; do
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

# The draft code_paths value from draft_rules' output in $tmp/rules.
draft_value() {
  sed -n 's/^kept: \([^ ]*\) .*/\1/p' "$tmp/rules" |
    awk '{ printf "%s%s", (NR > 1 ? ", " : ""), $0 } END { if (!NR) printf "," }'
}

if [ "$mode" = check ]; then
  read_checkout
  if [ -n "$need" ]; then
    draft_rules >"$tmp/rules"
    value=$(draft_value)
    echo "code_paths: missing"
    cat "$tmp/rules"
    echo "draft: code_paths: $value"
    echo "sorted by: the draft"
  else
    value=$(page_key "$page" code_paths)
    echo "code_paths: set: $value"
    echo "sorted by: the page"
  fi
  classify "$value" <"$tmp/files" | awk -F '\t' '
    {
      e = $1; if (index(e, "/")) sub(/\/.*/, "/", e)
      if (!(e in total)) order[++n] = e
      total[e]++
      if ($2 == "") docs[e]++; else code[e]++
    }
    function line(level, e, k) {
      if (!k) return
      if (k == total[e]) printf "%s: %s (%d file%s)\n", level, e, k, (k == 1 ? "" : "s")
      else printf "%s: %s (%d of %d files)\n", level, e, k, total[e]
    }
    END {
      for (i = 1; i <= n; i++) line("docs only", order[i], docs[order[i]])
      for (i = 1; i <= n; i++) line("everything else", order[i], code[order[i]])
    }'
  [ -z "$need" ]
  exit
fi

add=
if [ -n "$need" ]; then
  if [ -n "$given" ]; then
    add=$given
  else
    read_checkout
    draft_rules >"$tmp/rules"
    add=$(draft_value)
  fi
fi
ADD=${add:+code_paths: $add} awk 'NR > 1 && !done && /^---$/ { if (ENVIRON["ADD"] != "") print ENVIRON["ADD"]; done = 1 } { print }' "$page" >"$tmp/page" || exit 2
if [ "$mode" = print ]; then
  cat "$tmp/page"
else
  write_draft "$tmp/page" "$page"
fi
