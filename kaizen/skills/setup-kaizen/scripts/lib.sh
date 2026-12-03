# lib.sh: the helpers setup-kaizen's scripts share. Each script sources it
# from its own folder, never from another skill's:
#
#   . "$(dirname "$0")/lib.sh"
#
# It sets seeds_dir, the skill's seeds/ folder, and defines the functions
# below. It runs nothing else.

seeds_dir=$(cd "$(dirname "$0")/../seeds" && pwd) || exit 2

# need_mode <script> <mode> <allowed>...: exits 2 with a message unless
# <mode> is one of <allowed>.
need_mode() {
  _script=$1 _mode=$2
  shift 2
  for _allowed do
    [ "$_mode" = "$_allowed" ] && return 0
  done
  echo "$_script: unknown mode: $_mode" >&2
  exit 2
}

# setup_files: the setup files' pathspecs, one per word, to expand unquoted:
# the files this skill, /setup-home or /setup-matt-pocock-skills writes.
setup_files='kaizen.toml .pre-commit-config.yaml .claude/settings.json .gitignore AGENTS.md CLAUDE.md docs/agents projects'

# untracked_setup: each untracked setup file, one per line. Run it from the
# repo's root.
untracked_setup() {
  git ls-files --others --exclude-standard -- $setup_files
}

# home_root: the repo's root, from git.
home_root() {
  git rev-parse --show-toplevel
}

# home_path <root>: the root as a home writes it into its own files, from ~
# when it is under $HOME, so it holds no user name, and absolute otherwise.
home_path() {
  case "$1/" in
  "$HOME"/*) printf '%s\n' "~${1#"$HOME"}" ;;
  *) printf '%s\n' "$1" ;;
  esac
}

# expand_tilde <path>: the path with a leading ~ or ~/ expanded to $HOME.
expand_tilde() {
  case $1 in
  \~) printf '%s\n' "$HOME" ;;
  \~/*) printf '%s\n' "$HOME/${1#\~/}" ;;
  *) printf '%s\n' "$1" ;;
  esac
}

# real_dir <path>: the folder's physical path, ~ expanded, or nothing (and
# status 1) when it is no folder.
real_dir() {
  (cd "$(expand_tilde "$1")" 2>/dev/null && pwd -P)
}

# frontmatter <page>: the lines between a registry page's opening and closing
# `---`, or status 1 when the page has no such block.
frontmatter() {
  awk 'NR == 1 && $0 != "---" { exit 1 }
    NR > 1 && $0 == "---" { closed = 1; exit }
    NR > 1 { print }
    END { exit !closed }' "$1"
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

# page_path <page>: the page's `path`, as page_key reads it, with any trailing
# / trimmed (a lone / is kept).
page_path() {
  page_key "$1" path | sed 's#\(.\)/*$#\1#'
}

# home_page <root>: each registry page in projects/ whose path names the root,
# written from ~ or absolute, one per line. Run it from the root.
home_page() {
  _root=$1 _hpath=$(home_path "$1") _real=$(real_dir "$1")
  [ -d projects ] || return 0
  for _page in projects/*.md; do
    [ -f "$_page" ] && [ "$_page" != projects/README.md ] || continue
    _path=$(page_path "$_page")
    [ -n "$_path" ] || continue
    if [ "$_path" = "$_hpath" ] || [ "$_path" = "$_root" ] || [ "$(real_dir "$_path")" = "$_real" ]; then
      printf '%s\n' "$_page"
    fi
  done
}

# fill <placeholder> <value>: copies stdin to stdout with every <placeholder>
# replaced by <value>, both taken as plain text.
fill() {
  KEY=$1 VALUE=$2 awk '{
    out = ""
    while (p = index($0, ENVIRON["KEY"])) {
      out = out substr($0, 1, p - 1) ENVIRON["VALUE"]
      $0 = substr($0, p + length(ENVIRON["KEY"]))
    }
    print out $0
  }'
}

# write_draft <draft> <file> [<name>]: writes the draft file's content over
# <file>, through any link, creating its folder, and prints `written: <name>`;
# prints `in step: <name>` when <file> already equals it. <name> defaults to
# <file>. Returns 2 when the write fails.
write_draft() {
  _name=${3:-$2}
  if [ -f "$2" ] && cmp -s "$1" "$2"; then
    echo "in step: $_name"
  elif mkdir -p "$(dirname "$2")" && cat "$1" >"$2"; then
    echo "written: $_name"
  else
    return 2
  fi
}
