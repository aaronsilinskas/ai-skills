# lib.sh: the helpers auto-merge's scripts share. Each script sources it from
# its own folder:
#
#   . "$(dirname "$0")/lib.sh"
#
# It defines the functions below and runs nothing else.

# frontmatter <page>: the lines between a registry page's opening and closing
# `---`, or status 1 when the page has no such block.
frontmatter() {
  awk 'NR == 1 && $0 != "---" { exit 1 }
    NR > 1 && $0 == "---" { closed = 1; exit }
    NR > 1 { print }
    END { exit !closed }' "$1"
}

# has_key <page> <key>: whether the page's frontmatter sets <key>, read as the
# text before a line's first colon, trimmed.
has_key() {
  frontmatter "$1" | awk -v key="$2" '
    /^[ \t]*(#|$)/ { next }
    { k = $0; sub(/:.*/, "", k); gsub(/^[ \t]+|[ \t]+$/, "", k); if (k == key) found = 1 }
    END { exit !found }'
}

# page_key <page> <key>: the value of the frontmatter's first <key>: line, with
# surrounding spaces and one pair of matching quotes stripped. Prints nothing
# when the page has no frontmatter block or no such key.
page_key() {
  frontmatter "$1" 2>/dev/null | awk -v key="$2" '
    /^[ \t]*(#|$)/ { next }
    {
      k = $0; sub(/:.*/, "", k); gsub(/^[ \t]+|[ \t]+$/, "", k)
      if (k != key) next
      v = $0; sub(/^[^:]*:/, "", v); gsub(/^[ \t]+|[ \t]+$/, "", v)
      if (v ~ /^".*"$/ || v ~ /^\047.*\047$/) v = substr(v, 2, length(v) - 2)
      print v
      exit
    }'
}

# need_page <script> <page>: exits 2 with a message unless <page> is a file
# with a frontmatter block.
need_page() {
  if [ ! -f "$2" ]; then
    echo "$1: no such page: $2" >&2
    exit 2
  fi
  if ! frontmatter "$2" >/dev/null; then
    echo "$1: $2 has no frontmatter block; run /setup-home" >&2
    exit 2
  fi
}

# expand_tilde <path>: the path with a leading ~ or ~/ expanded to $HOME.
expand_tilde() {
  case $1 in
  \~) printf '%s\n' "$HOME" ;;
  \~/*) printf '%s\n' "$HOME/${1#\~/}" ;;
  *) printf '%s\n' "$1" ;;
  esac
}

# outside_entry <entries>: prints the first of the comma-separated code_paths
# <entries>, trimmed, that is not relative to the repo's root (it starts with
# / or ./, or holds a .. segment), or status 1 when every entry is.
outside_entry() {
  printf '%s\n' "$1" | tr ',' '\n' | sed 's/^[[:blank:]]*//; s/[[:blank:]]*$//' |
    grep -E '^(/|\./)|(^|/)\.\.(/|$)' | head -n 1 | grep .
}

# classify <entries>: reads repo-relative paths from stdin, one per line, and
# prints each as `<path><TAB><entry>`, where <entry> is the first of the
# comma-separated code_paths <entries> that covers it, or empty when none
# does. Blank lines are skipped.
#
# An entry ending in / covers everything under that folder, and any other
# entry names one file. An entry holding * or ? is a glob matched against the
# whole path: * and ? never cross /, ** as a whole segment matches any number
# of folders, and a glob ending in / covers everything under each folder it
# matches. Brackets are always literal.
classify() {
  awk -v entries="$1" '
    function glob_re(g,  segs, n, i, j, c, s, re) {
      if (g ~ /\/$/) g = g "**"
      n = split(g, segs, "/")
      re = "^"
      for (i = 1; i <= n; i++) {
        if (segs[i] == "**") { re = re (i == n ? ".*" : "([^/]+/)*"); continue }
        s = segs[i]
        for (j = 1; j <= length(s); j++) {
          c = substr(s, j, 1)
          if (c == "*") re = re "[^/]*"
          else if (c == "?") re = re "[^/]"
          else if (c == "^") re = re "\\^"
          else if (c == "\\") re = re "\\\\"
          else if (c == "]") re = re "[]]"
          else if (index(".[()+{}|$", c)) re = re "[" c "]"
          else re = re c
        }
        if (i < n) re = re "/"
      }
      return re "$"
    }
    function covers(e, p) {
      if (e ~ /[*?]/) return p ~ glob_re(e)
      if (e ~ /\/$/) return substr(p, 1, length(e)) == e
      return p == e
    }
    BEGIN {
      m = split(entries, raw, ",")
      for (i = 1; i <= m; i++) {
        e = raw[i]; gsub(/^[ \t]+|[ \t]+$/, "", e)
        if (e != "") E[++n] = e
      }
    }
    /^[ \t]*$/ { next }
    {
      hit = ""
      for (i = 1; i <= n; i++) if (covers(E[i], $0)) { hit = E[i]; break }
      print $0 "\t" hit
    }'
}

# write_draft <draft> <file>: writes the draft file's content over <file>,
# through any link, and prints `written: <file>`; prints `in step: <file>` when
# <file> already equals it. Returns 2 when the write fails.
write_draft() {
  if [ -f "$2" ] && cmp -s "$1" "$2"; then
    echo "in step: $2"
  elif cat "$1" >"$2"; then
    echo "written: $2"
  else
    return 2
  fi
}
