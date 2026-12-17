# Shared by this skill's scripts, which source it from their own folder:
#   . "$(dirname "$0")/lib.sh"
# It holds the one copy of the home path, ~ expansion and the registry page
# parser (parse_page and page_value), so every script reads a page and a path
# the same way.

# Creates the file $1 holding stdin, only while no file is there: when one
# is, it prints "changed since read: $1", writes nothing and fails, so a file
# that turned up after the read is never overwritten.
create_file() {
  if [ -e "$1" ] || ! (set -C; : >"$1") 2>/dev/null; then
    [ -e "$1" ] && echo "changed since read: $1"
    return 1
  fi
  cat >"$1"
}

# Prints $1 with a leading ~ expanded to $HOME.
expand_tilde() {
  case "$1" in
    "~") printf '%s\n' "$HOME" ;;
    "~/"*) printf '%s\n' "$HOME/${1#"~/"}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# Prints $1 as a folder to compare: ~ expanded and trailing / dropped, so
# "~/<dir>/", "~/<dir>" and "$HOME/<dir>" print the same.
folder() {
  _lib_f=$(expand_tilde "$1")
  while [ "$_lib_f" != / ] && [ "${_lib_f%/}" != "$_lib_f" ]; do
    _lib_f=${_lib_f%/}
  done
  printf '%s\n' "$_lib_f"
}

# Prints the absolute folder $1 as a home writes it into its own files: from
# ~ when it is under $HOME, so it holds no user name, and absolute otherwise.
home_path() {
  case "$1/" in
    "$HOME"/*) printf '%s\n' "~${1#"$HOME"}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# Whether the page path $1 names the folder $2: equal as folders, or the
# same folder on disk.
names_folder() {
  _lib_a=$(folder "$1")
  _lib_b=$(folder "$2")
  [ "$_lib_a" = "$_lib_b" ] && return 0
  [ -d "$_lib_a" ] && [ -d "$_lib_b" ] &&
    [ "$(cd "$_lib_a" && pwd -P)" = "$(cd "$_lib_b" && pwd -P)" ]
}

# Prints each page's name, projects/*.md but README.md, in name order, from
# the current directory, the home's root.
page_names() {
  [ -d projects ] || return 0
  find projects -maxdepth 1 -type f -name '*.md' ! -name README.md |
    sed -e 's#^projects/##' -e 's#\.md$##' | LC_ALL=C sort
}

# Classes the page file $1: "readable<TAB>path<TAB>github<TAB>public", or
# "unreadable<TAB><what is wrong>". The format is the page format that
# project-registry.md describes: a first line ---, key: value lines, a closing
# --- required. A value's matching quotes are stripped, and path's trailing /
# dropped.
parse_page() {
  _lib_page "" "$1"
}

# Prints the value of the key $2 in the page file $1, read as parse_page reads
# it, and fails when the page's frontmatter is unreadable or sets no $2.
page_value() {
  _lib_page "$2" "$1"
}

# The one page parser: with key $1 empty, parse_page's output for the page
# file $2; otherwise page_value's.
_lib_page() {
  awk -v want="$1" '
    function trim(s) { sub(/^[ \t]+/, "", s); sub(/[ \t]+$/, "", s); return s }
    function bad(why) { if (want == "") print "unreadable\t" why; done = 1; exit (want != "") }
    NR == 1 { if ($0 != "---") bad("its first line is not ---"); next }
    $0 == "---" { closed = 1; exit }
    {
      t = trim($0)
      if (t == "" || substr(t, 1, 1) == "#") next
      i = index($0, ":")
      if (i == 0) bad("its frontmatter line \"" $0 "\" is not key: value")
      v = trim(substr($0, i + 1))
      q = substr(v, 1, 1)
      if (length(v) >= 2 && (q == "\"" || q == "'\''") && substr(v, length(v)) == q) v = substr(v, 2, length(v) - 2)
      f[trim(substr($0, 1, i - 1))] = v
    }
    END {
      if (done) exit (want != "")
      if (NR == 0) bad("it is empty")
      if (!closed) bad("its frontmatter has no closing ---")
      if (want != "") { if (!(want in f)) exit 1; print f[want]; exit }
      if (!("path" in f)) bad("it sets no path")
      if (!("github" in f)) bad("it sets no github")
      if (!("public" in f)) bad("it sets no public")
      p = f["path"]
      while (length(p) > 1 && substr(p, length(p)) == "/") p = substr(p, 1, length(p) - 1)
      if (p !~ /^(\/|~$|~\/)/) bad("its path is not absolute or from ~")
      if (f["github"] !~ /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/) bad("its github is not owner/repo")
      if (f["public"] != "true" && f["public"] != "false") bad("its public is not true or false")
      print "readable\t" p "\t" f["github"] "\t" f["public"]
    }' "$2"
}

# Prints the owner/repo of the GitHub repo that the checkout $1's origin
# names, or nothing when it has no origin or names another host. SSH
# (git@github.com:, ssh://git@github.com[:port]/) and HTTPS forms match, with
# or without .git and a trailing /. The URL is parsed in this pipeline and
# never printed, since an HTTPS remote can carry a token.
origin_repo() {
  git -C "${1:-.}" remote get-url origin 2>/dev/null |
    sed -nE 's#/$##; s#\.git$##; s#^(git@github\.com:|ssh://git@github\.com(:[0-9]+)?/|https://([^@/]+@)?github\.com/)([^/]+/[^/]+)$#\4#p'
}

# Prints "<nameWithOwner> <VISIBILITY>" for the repo $1, or fails with gh's
# message on stderr. For tests, SETUP_HOME_REPOS names a file read in place of
# gh repo view, one line per repo: "<owner/repo asked> <nameWithOwner>
# <VISIBILITY>"; a repo with no line fails as gh does.
repo_view() {
  if [ -n "${SETUP_HOME_REPOS-}" ]; then
    awk -v r="$1" '
      tolower($1) == tolower(r) { print $2, $3; found = 1; exit }
      END { if (!found) { print "GraphQL: Could not resolve to a Repository with the name '\''" r "'\''." > "/dev/stderr"; exit 1 } }' "$SETUP_HOME_REPOS"
  else
    gh repo view "$1" --json nameWithOwner,visibility -q '.nameWithOwner + " " + .visibility'
  fi
}
