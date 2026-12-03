#!/bin/sh
# Ignores agent worktrees in .gitignore, in the current directory, the home's
# root. A line ignores them when, its whitespace and then its leading and
# trailing / stripped, it is .claude/worktrees.
#
# Usage: sh gitignore.sh [--check | --print]
#
#   (no option)  appends the line .claude/worktrees/, after a newline when
#                the file lacks a final one, or creates .gitignore holding
#                it; prints "added .claude/worktrees/ to .gitignore",
#                "created .gitignore" or "already held: .gitignore"; when a
#                .gitignore turns up as it creates one, prints
#                "changed since read: .gitignore", writes nothing, exits 1
#   --check      prints "in step" or "missing", and changes nothing
#   --print      writes .gitignore as the write would leave it to stdout,
#                and changes nothing, so
#                `sh gitignore.sh --print | diff -u .gitignore -`
#                is the write's diff; with the file absent, the output is
#                the new file's content

. "$(dirname "$0")/lib.sh"

mode=write
case "${1-}" in --check | --print) mode=${1#--}; shift ;; esac
if [ $# -ne 0 ]; then
  echo "usage: sh gitignore.sh [--check | --print]" >&2
  exit 2
fi
file=.gitignore
line=.claude/worktrees/

if [ -f "$file" ] && awk '
  { gsub(/^[[:space:]]+|[[:space:]]+$/, ""); gsub(/^\/+|\/+$/, "") }
  $0 == ".claude/worktrees" { found = 1; exit }
  END { exit !found }' "$file"; then
  case $mode in
    check) echo "in step" ;;
    print) cat "$file" ;;
    write) echo "already held: $file" ;;
  esac
  exit 0
fi

case $mode in
  check) echo missing ;;
  print)
    if [ -f "$file" ]; then
      cat "$file"
      [ -n "$(tail -c 1 "$file")" ] && echo
    fi
    echo "$line"
    ;;
  write)
    if [ -f "$file" ]; then
      {
        [ -n "$(tail -c 1 "$file")" ] && echo
        echo "$line"
      } >>"$file" && echo "added $line to $file"
    else
      echo "$line" | create_file "$file" && echo "created $file"
    fi
    ;;
esac
