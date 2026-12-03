#!/bin/sh
#
# leak-remove.sh: the leak check's Remove fix: rewrites one line of a file
# without a match, putting the replacement in its place. Run it from the
# home's root, with the file and line the finding names, the match, and the
# replacement, such as a placeholder `~/<dir>` for a path, or an empty one:
#
#   sh <skill base directory>/scripts/leak-remove.sh print <file> <line> <match> <replacement>
#   sh <skill base directory>/scripts/leak-remove.sh write <file> <line> <match> <replacement>
#
# Every occurrence of <match> on that line is replaced, both taken as plain
# text; every other line and byte of the file is kept. print prints the whole
# file as write would leave it, so `print ... | diff -u <file> -` shows the
# draft. write writes it, through any link, and prints `written:`, or
# `in step:` when the line no longer holds the match. A line that is not in
# the file is an error (exit 2).

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 5 ]; then
  echo "usage: leak-remove.sh print|write <file> <line> <match> <replacement>" >&2
  exit 2
fi
mode=$1 file=$2 line=$3
need_mode leak-remove.sh "$mode" print write
case $line in '' | *[!0-9]*)
  echo "leak-remove.sh: not a line number: $line" >&2
  exit 2
  ;;
esac
if [ ! -f "$file" ]; then
  echo "leak-remove.sh: no such file: $file" >&2
  exit 2
fi
if [ -z "$4" ]; then
  echo "leak-remove.sh: empty match" >&2
  exit 2
fi

tmp=$(mktemp) || exit 2
trap 'rm -f "$tmp"' EXIT
LINE=$line KEY=$4 VALUE=$5 awk '
  NR == ENVIRON["LINE"] + 0 {
    seen = 1
    out = ""
    while (p = index($0, ENVIRON["KEY"])) {
      out = out substr($0, 1, p - 1) ENVIRON["VALUE"]
      $0 = substr($0, p + length(ENVIRON["KEY"]))
    }
    $0 = out $0
  }
  { print }
  END { if (!seen) exit 3 }' "$file" >"$tmp"
case $? in
0) ;;
3)
  echo "leak-remove.sh: $file has no line $line" >&2
  exit 2
  ;;
*) exit 2 ;;
esac

case $mode in
print) cat "$tmp" ;;
write) write_draft "$tmp" "$file" "$file:$line" ;;
esac
