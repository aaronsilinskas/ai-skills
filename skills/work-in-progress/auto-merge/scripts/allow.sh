#!/bin/sh
#
# allow.sh: reads, prints or writes the home AGENTS.md line that turns this
# skill on and records the levels each project may auto-merge. Run it from the
# home's root, naming the project by its registry page's name:
#
#   sh "${CLAUDE_SKILL_DIR}/scripts/allow.sh" read <project>
#   sh "${CLAUDE_SKILL_DIR}/scripts/allow.sh" print <project> <level>...
#   sh "${CLAUDE_SKILL_DIR}/scripts/allow.sh" write <project> <level>...
#
# The line, one per AGENTS.md, anywhere in it:
#
#   - **Auto-merge.** After opening a PR in a project named here, call the
#     Skill tool with "auto-merge" for its PR mode. Levels that may
#     auto-merge: <project>: <level>, <level>; <project>: none.
#
# (on one line). A <level> is `docs only` or `everything else`; `none` alone
# records a project that may auto-merge nothing.
#
# read prints `allowed: <level>, ...` and exits 0, or exits 1 printing
# `allowed: none` with a reason: `(listed as none)`, `(not listed)` or
# `(no auto-merge line)`.
#
# print prints the whole AGENTS.md as write would leave it, so
# `print ... | diff -u AGENTS.md -` shows the draft. write writes it and prints
# `written: AGENTS.md` or `in step: AGENTS.md`. Both set the project's levels
# in the line, given in any order or `none`, and keep every other project's.
# When AGENTS.md has no line, they add it just before a `## Home` heading,
# which /setup-home keeps equal to its seed, or else at the end.
#
# Each mode exits 2 with a `finding:` line, writing nothing, when AGENTS.md is
# missing, holds more than one auto-merge line, or holds one it can't read.

. "$(dirname "$0")/lib.sh"

usage() {
  echo "usage: allow.sh read <project> | print|write <project> <level>..." >&2
  exit 2
}
[ "$#" -ge 2 ] || usage
mode=$1 project=$2
shift 2
case $mode in
read) [ "$#" -eq 0 ] || usage ;;
print | write) [ "$#" -ge 1 ] || usage ;;
*) usage ;;
esac
case $project in
'' | *[!A-Za-z0-9._-]*)
  echo "allow.sh: not a registry page name: $project" >&2
  exit 2
  ;;
esac

mark='- **Auto-merge.**'
head="$mark"' After opening a PR in a project named here, call the Skill tool with "auto-merge" for its PR mode. Levels that may auto-merge: '
file=AGENTS.md
if [ ! -f "$file" ]; then
  echo "finding: there is no AGENTS.md here; run this from the home's root"
  exit 2
fi

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
trap 'exit 2' INT TERM

# The line's entries as `<project><TAB><levels>`, one per line, in $tmp/entries;
# $tmp/count holds how many auto-merge lines there are.
MARK=$mark HEAD=$head awk -v entries="$tmp/entries" '
  index($0, ENVIRON["MARK"]) != 1 { next }
  { count++ }
  count > 1 { next }
  index($0, ENVIRON["HEAD"]) != 1 { bad = 1; next }
  {
    rest = substr($0, length(ENVIRON["HEAD"]) + 1)
    if (rest !~ /\.$/) { bad = 1; next }
    rest = substr(rest, 1, length(rest) - 1)
    n = split(rest, parts, "; ")
    for (i = 1; i <= n; i++) {
      p = index(parts[i], ": ")
      if (!p) { bad = 1; continue }
      name = substr(parts[i], 1, p - 1); levels = substr(parts[i], p + 2)
      if (name !~ /^[A-Za-z0-9._-]+$/ || seen[name]++) { bad = 1; continue }
      m = split(levels, L, ", ")
      if (m == 0) bad = 1
      for (j = 1; j <= m; j++)
        if (!(L[j] == "docs only" || L[j] == "everything else" || (L[j] == "none" && m == 1))) bad = 1
      printf "%s\t%s\n", name, levels > entries
    }
  }
  END { print count + 0 > (entries ".count"); exit bad }' "$file"
bad=$?
count=$(cat "$tmp/entries.count")
touch "$tmp/entries"
if [ "$count" -gt 1 ]; then
  echo "finding: AGENTS.md holds $count auto-merge lines; keep one"
  exit 2
fi
if [ "$bad" -ne 0 ]; then
  echo "finding: AGENTS.md's auto-merge line is not as allow.sh writes it; fix it by hand or run setup mode again"
  exit 2
fi

if [ "$mode" = read ]; then
  if [ "$count" -eq 0 ]; then
    echo "allowed: none (no auto-merge line)"
    exit 1
  fi
  levels=$(awk -F '\t' -v p="$project" '$1 == p { print $2 }' "$tmp/entries")
  case $levels in
  '') echo "allowed: none (not listed)" ;;
  none) echo "allowed: none (listed as none)" ;;
  *)
    echo "allowed: $levels"
    exit 0
    ;;
  esac
  exit 1
fi

# The given levels, checked, in level order.
docs= rest= none=
for level do
  case $level in
  'docs only') docs=1 ;;
  'everything else') rest=1 ;;
  none) none=1 ;;
  *)
    echo "allow.sh: not a level: $level (docs only, everything else or none)" >&2
    exit 2
    ;;
  esac
done
if [ -n "$none" ] && [ -n "$docs$rest" ]; then
  echo "allow.sh: none cannot go with a level" >&2
  exit 2
fi
levels=none
[ -n "$docs" ] && levels='docs only'
[ -n "$rest" ] && levels="${docs:+docs only, }everything else"

line=$head$(awk -F '\t' -v p="$project" -v l="$levels" '
  $1 == p { $2 = l; found = 1 }
  { printf "%s%s: %s", (NR > 1 ? "; " : ""), $1, $2 }
  END { if (!found) printf "%s%s: %s", (NR ? "; " : ""), p, l }' "$tmp/entries").

MARK=$mark LINE=$line awk '
  index($0, ENVIRON["MARK"]) == 1 { print ENVIRON["LINE"]; done = 1; next }
  !done && $0 == "## Home" { print ENVIRON["LINE"]; print ""; done = 1 }
  { print; last = $0 }
  END {
    if (done) exit
    if (last != "" && last !~ /^- /) print ""
    print ENVIRON["LINE"]
  }' "$file" >"$tmp/draft" || exit 2

if [ "$mode" = print ]; then
  cat "$tmp/draft"
else
  write_draft "$tmp/draft" "$file"
fi
