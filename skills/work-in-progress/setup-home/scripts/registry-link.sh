#!/bin/sh
# Links a page in projects/README.md's ## Pages list, in the current
# directory, the home's root. The link is the line "- [<name>](<name>.md)".
#
# Usage: sh registry-link.sh [--check | --print] <page name>
#
#   (no option)  inserts the link among the list's links in name order,
#                ignoring letter case, or appends a ## Pages section holding
#                it at the README's end when it has no ## Pages heading;
#                prints "added the <name> link" or "already held: the <name> link"
#   --check      prints "linked" or "missing", and changes nothing
#   --print      writes the README as the insert would leave it to stdout,
#                and changes nothing, so
#                `sh registry-link.sh --print <name> | diff -u projects/README.md -`
#                is the insert's diff
#
# Every other line stays as it is.

mode=write
case "${1-}" in --check | --print) mode=${1#--}; shift ;; esac
if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo "usage: sh registry-link.sh [--check | --print] <page name>" >&2
  exit 2
fi
name=$1
readme=projects/README.md
[ -f "$readme" ] || { echo "registry-link.sh: no $readme" >&2; exit 1; }
link="- [$name]($name.md)"

if awk -v link="$link" '
  /^## / { in_pages = ($0 ~ /^## Pages[[:space:]]*$/) }
  in_pages && $0 == link { found = 1 }
  END { exit !found }' "$readme"; then
  case $mode in
    check) echo linked ;;
    print) cat "$readme" ;;
    write) echo "already held: the $name link" ;;
  esac
  exit 0
fi
if [ "$mode" = check ]; then
  echo missing
  exit 0
fi

# --print leaves the home untouched, so its copy goes to a temporary file.
tmp=$readme.tmp
[ "$mode" = print ] && tmp=$(mktemp)

# In the ## Pages section, the link goes before the first link whose name
# sorts after it, else just after the last link, else at the section's end
# after one blank line. With no ## Pages heading, a new section ends the file.
awk -v link="$link" -v name="$name" '
  function flush_blanks() { for (; blanks > 0; blanks--) print "" }
  function insert_at_end(next_heading) {
    if (last_link) { print link; flush_blanks(); return }
    print ""; if (blanks) blanks--
    print link
    if (blanks) flush_blanks(); else if (next_heading) print ""
  }
  in_pages && /^## / { if (!done) { insert_at_end(1); done = 1 } else flush_blanks(); in_pages = 0 }
  !seen && /^## Pages[[:space:]]*$/ { in_pages = 1; seen = 1; print; next }
  in_pages && !done {
    if ($0 ~ /^[[:space:]]*$/) { blanks++; next }
    if (match($0, /^- \[[^]]*\]/)) {
      if (tolower(substr($0, 4, RLENGTH - 4)) > tolower(name)) {
        flush_blanks(); print link; print; done = 1; next
      }
      flush_blanks(); print; last_link = 1; next
    }
    if (last_link) { print link; done = 1 }
    flush_blanks(); print; next
  }
  { flush_blanks(); print }
  END {
    if (in_pages && !done) insert_at_end(0)
    else flush_blanks()
    if (!seen) { print ""; print "## Pages"; print ""; print link }
  }' "$readme" >"$tmp" || { rm -f "$tmp"; exit 1; }

if [ "$mode" = print ]; then
  cat "$tmp" && rm -f "$tmp"
else
  mv "$tmp" "$readme" && echo "added the $name link"
fi
