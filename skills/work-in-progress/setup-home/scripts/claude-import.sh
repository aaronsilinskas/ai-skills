#!/bin/sh
# Imports AGENTS.md into CLAUDE.md, in the current directory, the home's root.
# The import is a line @AGENTS.md; a line that is @AGENTS.md or @./AGENTS.md,
# whitespace aside, holds it. With no AGENTS.md there is nothing to import.
#
# Usage: sh claude-import.sh [--check | --print]
#
#   (no option)  creates CLAUDE.md holding the one line @AGENTS.md, or adds
#                @AGENTS.md and one blank line above an existing CLAUDE.md's
#                content; prints "created CLAUDE.md", "added the import to
#                CLAUDE.md", "already held: CLAUDE.md", or "already held:
#                no AGENTS.md to import"; when a CLAUDE.md turns up as it
#                creates one, prints "changed since read: CLAUDE.md", writes
#                nothing and exits 1
#   --check      prints "in step" (no AGENTS.md, or the import is held) or
#                "missing", and changes nothing
#   --print      writes CLAUDE.md as the write would leave it to stdout, and
#                changes nothing, so
#                `sh claude-import.sh --print | diff -u CLAUDE.md -`
#                is the write's diff; with CLAUDE.md absent, the output is the
#                new file's content

. "$(dirname "$0")/lib.sh"

mode=write
case "${1-}" in --check | --print) mode=${1#--}; shift ;; esac
if [ $# -ne 0 ]; then
  echo "usage: sh claude-import.sh [--check | --print]" >&2
  exit 2
fi

held=
if [ ! -f AGENTS.md ]; then
  held="already held: no AGENTS.md to import"
elif [ -f CLAUDE.md ] && grep -Eq '^[[:space:]]*@(\./)?AGENTS\.md[[:space:]]*$' CLAUDE.md; then
  held="already held: CLAUDE.md"
fi
if [ -n "$held" ]; then
  case $mode in
    check) echo "in step" ;;
    print) [ ! -f CLAUDE.md ] || cat CLAUDE.md ;;
    write) echo "$held" ;;
  esac
  exit 0
fi

case $mode in
  check) echo missing ;;
  print)
    if [ -f CLAUDE.md ]; then
      printf '@AGENTS.md\n\n'
      cat CLAUDE.md
    else
      printf '@AGENTS.md\n'
    fi
    ;;
  write)
    if [ -f CLAUDE.md ]; then
      { printf '@AGENTS.md\n\n'; cat CLAUDE.md; } >CLAUDE.md.tmp &&
        mv CLAUDE.md.tmp CLAUDE.md && echo "added the import to CLAUDE.md"
    else
      printf '@AGENTS.md\n' | create_file CLAUDE.md && echo "created CLAUDE.md"
    fi
    ;;
esac
