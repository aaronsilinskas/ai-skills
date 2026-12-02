#!/bin/sh
#
# marker.sh: checks, prints or writes the home marker, kaizen.toml at the
# home's root: seeds/home-marker.toml with <owner>/<repo> replaced by the
# home's GitHub repo and <home path> by the home path. Run it from anywhere in
# the home's repo, naming the GitHub repo the prerequisites check printed:
#
#   sh <skill base directory>/scripts/marker.sh check <owner>/<repo>
#   sh <skill base directory>/scripts/marker.sh print <owner>/<repo>
#   sh <skill base directory>/scripts/marker.sh write <owner>/<repo>
#
# The home path is the root from git, written from ~ when it is under $HOME.
# A marker that exists is the home's, whatever it holds, so check prints
# `missing` (and exits 1) or `in step`, and write writes the draft only when
# kaizen.toml is still absent, printing `written:` or `in step:`. print prints
# the draft. Both values are escaped for a TOML string.

if [ "$#" -ne 2 ]; then
  echo "usage: marker.sh check|print|write <owner>/<repo>" >&2
  exit 2
fi
mode=$1 repo=$2
case $mode in check | print | write) ;; *)
  echo "marker.sh: unknown mode: $mode" >&2
  exit 2
  ;;
esac
case $repo in ?*/?*) ok=1 ;; *) ok= ;; esac
case $repo in */*/* | *[!A-Za-z0-9_./-]*) ok= ;; esac
if [ -z "$ok" ]; then
  echo "marker.sh: not owner/repo: $repo" >&2
  exit 2
fi
seed=$(cd "$(dirname "$0")/../seeds" && pwd)/home-marker.toml || exit 2
root=$(git rev-parse --show-toplevel) || exit 2
case "$root/" in "$HOME"/*) hpath="~${root#"$HOME"}" ;; *) hpath=$root ;; esac
marker=$root/kaizen.toml

draft() {
  REPO=$repo HPATH=$hpath awk '
    function toml(s) { gsub(/\\/, "\\\\", s); gsub(/"/, "\\\"", s); return s }
    function fill(line, key, value,  p, out) {
      while (p = index(line, key)) {
        out = out substr(line, 1, p - 1) value
        line = substr(line, p + length(key))
      }
      return out line
    }
    {
      $0 = fill($0, "<owner>/<repo>", toml(ENVIRON["REPO"]))
      print fill($0, "<home path>", toml(ENVIRON["HPATH"]))
    }' "$seed"
}

case $mode in
check)
  if [ -f "$marker" ]; then
    echo "in step"
  else
    echo missing
    exit 1
  fi
  ;;
print)
  draft
  ;;
write)
  if [ -f "$marker" ]; then
    echo "in step: kaizen.toml"
  else
    tmp=$(mktemp) || exit 2
    draft >"$tmp" && cat "$tmp" >"$marker" && echo "written: kaizen.toml" || rc=2
    rm -f "$tmp"
    exit "${rc:-0}"
  fi
  ;;
esac
