#!/bin/sh
#
# issue-tracker.sh: checks, prints or writes the issue-tracker doc's draft:
# seeds/issue-tracker.md with <flag> replaced by the value pr-flag.sh reads
# from the doc, so the home keeps its PR flag. Run it from the home's root:
#
#   sh <skill base directory>/scripts/issue-tracker.sh check docs/agents/issue-tracker.md
#   sh <skill base directory>/scripts/issue-tracker.sh print docs/agents/issue-tracker.md
#   sh <skill base directory>/scripts/issue-tracker.sh write docs/agents/issue-tracker.md
#   sh <skill base directory>/scripts/issue-tracker.sh write docs/agents/issue-tracker.md <edited draft>
#
# check prints `missing`, `differs` or `in step`, and exits 1 when the doc
# needs a write. print prints the draft, so `print ... | diff -u <doc> -` shows
# its diff. write writes the draft in place, through any link, and prints
# `written:` or `in step:`. Given an edited draft, a file holding the draft as
# the user edited it, write writes that file's content instead. The flag is
# copied as text, whatever characters it holds.

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 2 ] && ! { [ "$#" -eq 3 ] && [ "$1" = write ]; }; then
  echo "usage: issue-tracker.sh check|print|write <issue-tracker doc> | issue-tracker.sh write <issue-tracker doc> <edited draft>" >&2
  exit 2
fi
mode=$1 doc=$2 edited=${3:-}
need_mode issue-tracker.sh "$mode" check print write
if [ -n "$edited" ]; then
  if [ ! -f "$edited" ]; then
    echo "issue-tracker.sh: no such file: $edited" >&2
    exit 2
  fi
  write_draft "$edited" "$doc"
  exit
fi
flag=$(sh "$(dirname "$0")/pr-flag.sh" "$doc") || exit 2
tmp=$(mktemp) || exit 2
trap 'rm -f "$tmp"' EXIT
fill '<flag>' "$flag" <"$seeds_dir/issue-tracker.md" >"$tmp" || exit 2

case $mode in
check)
  if [ ! -f "$doc" ]; then
    echo missing
    exit 1
  elif cmp -s "$tmp" "$doc"; then
    echo "in step"
  else
    echo differs
    exit 1
  fi
  ;;
print)
  cat "$tmp"
  ;;
write)
  write_draft "$tmp" "$doc"
  ;;
esac
