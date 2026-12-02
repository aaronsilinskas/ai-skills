#!/bin/sh
#
# issue-tracker.sh: checks, prints or writes the issue-tracker doc's draft:
# seeds/issue-tracker.md with <flag> replaced by the value pr-flag.sh reads
# from the doc, so the home keeps its PR flag. Run it from the home's root:
#
#   sh <skill base directory>/scripts/issue-tracker.sh check docs/agents/issue-tracker.md
#   sh <skill base directory>/scripts/issue-tracker.sh print docs/agents/issue-tracker.md
#   sh <skill base directory>/scripts/issue-tracker.sh write docs/agents/issue-tracker.md
#
# check prints `missing`, `differs` or `in step`, and exits 1 when the doc
# needs a write. print prints the draft, so `print ... | diff -u <doc> -` shows
# its diff. write writes the draft in place, through any link, and prints
# `written:` or `in step:`. The flag is copied as text, whatever characters it
# holds.

if [ "$#" -ne 2 ]; then
  echo "usage: issue-tracker.sh check|print|write <issue-tracker doc>" >&2
  exit 2
fi
mode=$1 doc=$2
case $mode in check | print | write) ;; *)
  echo "issue-tracker.sh: unknown mode: $mode" >&2
  exit 2
  ;;
esac
here=$(cd "$(dirname "$0")" && pwd) || exit 2
flag=$(sh "$here/pr-flag.sh" "$doc") || exit 2
tmp=$(mktemp) || exit 2
FLAG=$flag awk '{
  while (p = index($0, "<flag>")) {
    out = out substr($0, 1, p - 1) ENVIRON["FLAG"]
    $0 = substr($0, p + 6)
  }
  print out $0
  out = ""
}' "$here/../seeds/issue-tracker.md" >"$tmp"

rc=0
case $mode in
check)
  if [ ! -f "$doc" ]; then
    echo missing
    rc=1
  elif cmp -s "$tmp" "$doc"; then
    echo "in step"
  else
    echo differs
    rc=1
  fi
  ;;
print)
  cat "$tmp"
  ;;
write)
  if [ -f "$doc" ] && cmp -s "$tmp" "$doc"; then
    echo "in step: $doc"
  else
    mkdir -p "$(dirname "$doc")" && cat "$tmp" >"$doc" && echo "written: $doc" || rc=2
  fi
  ;;
esac
rm -f "$tmp"
exit "$rc"
