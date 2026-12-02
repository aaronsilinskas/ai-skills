#!/bin/sh
# Reads and writes the home's project registry, projects/ at the home's root:
# a project's page facts, its page, and projects/README.md.
#
# Usage: sh registry.sh facts [<dir>]
#        sh registry.sh pages
#        sh registry.sh page [--check | --print] [<dir>]
#        sh registry.sh readme [--check | --print]
#
# <dir> is a project's folder, the home's root when left out; a leading ~ is
# expanded. Every command runs against the home the current directory is in.
#
#   facts       the project's page values, one "key: value" line each:
#               path (its checkout root, from ~ when under $HOME), github
#               (gh repo view's nameWithOwner for the repo origin names),
#               public (true when that repo is PUBLIC) and name (the repo part
#               of origin's owner/repo, the page name); the remote URL is
#               parsed in the pipeline that reads it and never printed
#   pages       one line per page, projects/*.md but README.md, in name order,
#               or "none":
#                 "readable: <name>: path <path>, github <github>, public
#                 <public>; <GitHub's answer>", with "; the home's page" when
#                 its path names the home's root; GitHub's answer is "agrees
#                 with GitHub", "differs from GitHub, which says github
#                 <github>, public <public>" or "GitHub: <gh's message>"
#                 "unreadable: <name>: <what is wrong>"
#   page        the project's page:
#     --check   "in step: <name>" when a readable page's path names the
#               folder, "taken: projects/<name>.md ..." when none does but
#               that file exists, or "missing: projects/<name>.md"
#     --print   the page the write would leave: the seed filled from facts
#               when missing, the page as it is when in step
#     (none)    writes the filled seed when missing; prints
#               "wrote: projects/<name>.md" or "already held: ..."
#   readme      projects/README.md linking every page in ## Pages:
#     --check   "absent", or "missing: <name>" for each page with no link and
#               "no page: <name>" for each link with no page, or "in step";
#               the home's page counts as a page while page --check finds it
#               missing, since the Page part proposes it
#     --print   the README the write would leave, with that page's link too
#     (none)    creates the README from its seed when absent, then links each
#               page that exists; prints "created projects/README.md", one
#               "added the <name> link" per link, or "already held: ..."
#
# A taken page name, a folder that isn't a git checkout, an origin that isn't
# GitHub's, or a gh repo view that fails exits 1 with its reason on stderr,
# "registry.sh: ...", and writes nothing.
#
# For tests, SETUP_HOME_REPOS names a file read in place of gh repo view, one
# line per repo: "<owner/repo asked> <nameWithOwner> <VISIBILITY>"; a repo
# with no line fails as gh does.

script_dir=$(cd "$(dirname "$0")" && pwd) || exit 1
seeds=$script_dir/../seeds
tab=$(printf '\t')

usage() {
  echo "usage: sh registry.sh facts [<dir>] | pages | page [--check | --print] [<dir>] | readme [--check | --print]" >&2
  exit 2
}

fail() {
  echo "registry.sh: $*" >&2
  exit 1
}

expand() {
  case "$1" in
    "~") printf '%s\n' "$HOME" ;;
    "~/"*) printf '%s\n' "$HOME/${1#"~/"}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

tilde() {
  case "$1/" in
    "$HOME"/*) printf '%s\n' "~${1#"$HOME"}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# Prints "<nameWithOwner> <VISIBILITY>" for the repo $1, or fails with gh's
# message on stderr.
repo_view() {
  if [ -n "${SETUP_HOME_REPOS-}" ]; then
    awk -v r="$1" '
      tolower($1) == tolower(r) { print $2, $3; found = 1; exit }
      END { if (!found) { print "GraphQL: Could not resolve to a Repository with the name '\''" r "'\''." > "/dev/stderr"; exit 1 } }' "$SETUP_HOME_REPOS"
  else
    gh repo view "$1" --json nameWithOwner,visibility -q '.nameWithOwner + " " + .visibility'
  fi
}

# Sets f_top, f_path, f_github, f_public and f_name for the folder $1.
read_facts() {
  f_dir=$(expand "${1:-.}")
  f_top=$(git -C "$f_dir" rev-parse --show-toplevel 2>/dev/null) || fail "not a git checkout: ${1:-.}"
  f_repo=$(git -C "$f_top" remote get-url origin 2>/dev/null |
    sed -nE 's#/$##; s#\.git$##; s#^(git@github\.com:|ssh://git@github\.com(:[0-9]+)?/|https://([^@/]+@)?github\.com/)([^/]+/[^/]+)$#\4#p')
  [ -n "$f_repo" ] || fail "origin is not a GitHub repo: $f_top"
  f_answer=$(repo_view "$f_repo" 2>&1) || fail "gh repo view $f_repo: $f_answer"
  f_github=${f_answer%% *}
  case "${f_answer##* }" in PUBLIC) f_public=true ;; *) f_public=false ;; esac
  f_path=$(tilde "$f_top")
  f_name=${f_repo#*/}
}

# Whether the page path $1 names the folder $2.
names() {
  n_dir=$(expand "$1")
  case "$n_dir" in */) n_dir=${n_dir%/} ;; esac
  [ "$n_dir" = "$2" ] && return 0
  [ -d "$n_dir" ] && [ "$(cd "$n_dir" && pwd -P)" = "$(cd "$2" && pwd -P)" ]
}

# Prints each page's name, projects/*.md but README.md, in name order.
page_names() {
  [ -d projects ] || return 0
  find projects -maxdepth 1 -type f -name '*.md' ! -name README.md |
    sed -e 's#^projects/##' -e 's#\.md$##' | LC_ALL=C sort
}

# Classes the page file $1: "readable<TAB>path<TAB>github<TAB>public", or
# "unreadable<TAB><what is wrong>". The format is kaizen's registry parser's.
parse_page() {
  awk '
    function trim(s) { sub(/^[ \t]+/, "", s); sub(/[ \t]+$/, "", s); return s }
    function bad(why) { print "unreadable\t" why; done = 1; exit }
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
      if (done) exit
      if (NR == 0) bad("it is empty")
      if (!closed) bad("its frontmatter has no closing ---")
      if (!("path" in f)) bad("it sets no path")
      if (!("github" in f)) bad("it sets no github")
      if (!("public" in f)) bad("it sets no public")
      if (f["path"] !~ /^(\/|~$|~\/)/) bad("its path is not absolute or from ~")
      if (f["github"] !~ /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/) bad("its github is not owner/repo")
      if (f["public"] != "true" && f["public"] != "false") bad("its public is not true or false")
      print "readable\t" f["path"] "\t" f["github"] "\t" f["public"]
    }' "$1"
}

# Escapes $1 for the replacement side of a sed s||| command.
sed_value() {
  printf '%s\n' "$1" | sed 's/[&|\\]/\\&/g'
}

# Sets p_state to in-step, taken or missing for the project read_facts read,
# and p_line to the line page --check prints.
page_state() {
  p_state=missing
  p_line="missing: projects/$f_name.md"
  while IFS= read -r n; do
    [ -n "$n" ] || continue
    IFS=$tab read -r kind a rest <<EOF
$(parse_page "projects/$n.md")
EOF
    if [ "$kind" = readable ] && names "$a" "$f_top"; then
      p_state=in-step
      p_line="in step: $n"
      p_held=projects/$n.md
      return 0
    fi
  done <<EOF
$(page_names)
EOF
  [ -f "projects/$f_name.md" ] || return 0
  p_state=taken
  IFS=$tab read -r kind a rest <<EOF
$(parse_page "projects/$f_name.md")
EOF
  if [ "$kind" = readable ]; then
    p_line="taken: projects/$f_name.md names $a"
  else
    p_line="taken: projects/$f_name.md is unreadable: $a"
  fi
}

fill_page() {
  sed -e "s|<path>|$(sed_value "$f_path")|g" -e "s|<github>|$(sed_value "$f_github")|g" \
    -e "s|<public>|$f_public|g" -e "s|<name>|$(sed_value "$f_name")|g" "$seeds/project-page.md"
}

# Builds the README the readme write would leave in "$r_tmp/projects/README.md",
# linking each page name on stdin, and logs what each link insert did in
# "$r_tmp/log".
build_readme() {
  r_tmp=$(mktemp -d) || exit 1
  mkdir "$r_tmp/projects" || exit 1
  if [ -f projects/README.md ]; then
    cp projects/README.md "$r_tmp/projects/README.md"
  else
    sed -e '/^- \[<name>\]/d' "$seeds/registry-readme.md" >"$r_tmp/projects/README.md"
  fi
  : >"$r_tmp/log"
  while IFS= read -r n; do
    [ -n "$n" ] || continue
    (cd "$r_tmp" && sh "$script_dir/registry-link.sh" "$n") >>"$r_tmp/log" || exit 1
  done
}

root=$(git rev-parse --show-toplevel 2>/dev/null) || fail "not inside a git repo"
command=${1-}
[ $# -gt 0 ] && shift
mode=write
case "${1-}" in --check | --print) mode=${1#--}; shift ;; esac
case "$command" in
  facts)
    [ "$mode" = write ] && [ $# -le 1 ] || usage
    read_facts "${1:-$root}"
    cd "$root" || exit 1
    printf 'path: %s\ngithub: %s\npublic: %s\nname: %s\n' "$f_path" "$f_github" "$f_public" "$f_name"
    ;;
  pages)
    [ "$mode" = write ] && [ $# -eq 0 ] || usage
    cd "$root" || exit 1
    any=
    while IFS= read -r n; do
      [ -n "$n" ] || continue
      any=1
      IFS=$tab read -r kind a b c <<EOF
$(parse_page "projects/$n.md")
EOF
      if [ "$kind" != readable ]; then
        echo "unreadable: $n: $a"
        continue
      fi
      line="readable: $n: path $a, github $b, public $c"
      names "$a" "$root" && line="$line; the home's page"
      if answer=$(repo_view "$b" 2>&1); then
        case "${answer##* }" in PUBLIC) gh_public=true ;; *) gh_public=false ;; esac
        gh_name=$(printf '%s\n' "${answer%% *}" | tr '[:upper:]' '[:lower:]')
        if [ "$gh_name" = "$(printf '%s\n' "$b" | tr '[:upper:]' '[:lower:]')" ] && [ "$gh_public" = "$c" ]; then
          line="$line; agrees with GitHub"
        else
          line="$line; differs from GitHub, which says github ${answer%% *}, public $gh_public"
        fi
      else
        line="$line; GitHub: $(printf '%s' "$answer" | tr '\n' ' ')"
      fi
      echo "$line"
    done <<EOF
$(page_names)
EOF
    [ -n "$any" ] || echo none
    ;;
  page)
    [ $# -le 1 ] || usage
    read_facts "${1:-$root}"
    cd "$root" || exit 1
    page_state
    case "$mode.$p_state" in
      check.*) echo "$p_line" ;;
      *.taken) fail "$p_line" ;;
      print.in-step) cat "$p_held" ;;
      print.missing) fill_page ;;
      write.in-step) echo "already held: $p_held" ;;
      write.missing)
        mkdir -p projects &&
          fill_page >"projects/$f_name.md" && echo "wrote: projects/$f_name.md"
        ;;
    esac
    ;;
  readme)
    [ $# -eq 0 ] || usage
    proposed=
    if [ "$mode" != write ]; then
      read_facts "$root"
      cd "$root" || exit 1
      page_state
      [ "$p_state" != missing ] || proposed=$f_name
    fi
    cd "$root" || exit 1
    wanted=$(page_names)
    [ -z "$proposed" ] || wanted=$(printf '%s\n%s\n' "$wanted" "$proposed")
    if [ "$mode" = check ]; then
      if [ ! -f projects/README.md ]; then
        echo absent
        exit 0
      fi
      found=
      while IFS= read -r n; do
        [ -n "$n" ] || continue
        if [ "$(sh "$script_dir/registry-link.sh" --check "$n")" = missing ]; then
          echo "missing: $n"
          found=1
        fi
      done <<EOF
$wanted
EOF
      links=$(awk '
        /^## / { in_pages = ($0 ~ /^## Pages[[:space:]]*$/); next }
        in_pages && match($0, /^- \[[^]]*\]/) { print substr($0, 4, RLENGTH - 4) }' projects/README.md)
      while IFS= read -r n; do
        [ -n "$n" ] || continue
        if [ ! -f "projects/$n.md" ]; then
          echo "no page: $n"
          found=1
        fi
      done <<EOF
$links
EOF
      [ -n "$found" ] || echo "in step"
      exit 0
    fi
    build_readme <<EOF
$wanted
EOF
    if [ "$mode" = print ]; then
      cat "$r_tmp/projects/README.md"
    elif [ -f projects/README.md ] && cmp -s "$r_tmp/projects/README.md" projects/README.md; then
      echo "already held: projects/README.md"
    else
      created=
      [ -f projects/README.md ] || created=1
      mkdir -p projects && cp "$r_tmp/projects/README.md" projects/README.md || exit 1
      [ -z "$created" ] || echo "created projects/README.md"
      grep -v '^already linked: ' "$r_tmp/log"
    fi
    rm -rf "$r_tmp"
    ;;
  *) usage ;;
esac
