#!/bin/sh
#
# seed-copy.sh: checks, prints or writes a file this skill copies whole from
# one of its seeds, only when the file is absent: the hook entries' config and
# the home overlay. Run it from the home's root, naming the seed and the file:
#
#   sh <skill base directory>/scripts/seed-copy.sh check hook-entries.yaml .pre-commit-config.yaml
#   sh <skill base directory>/scripts/seed-copy.sh print home-overlay.md docs/agents/home-overlay.md
#   sh <skill base directory>/scripts/seed-copy.sh write home-overlay.md docs/agents/home-overlay.md
#
# The seed is a file name in seeds/. A file that exists is the home's, whatever
# it holds, so check prints `missing` (and exits 1) or `present`, and write
# copies the seed only when the file is still absent, creating its folder,
# and prints `written:` or `present, left as is:`. print prints the seed.

if [ "$#" -ne 3 ]; then
  echo "usage: seed-copy.sh check|print|write <seed> <file>" >&2
  exit 2
fi
mode=$1 name=$2 file=$3
case $mode in check | print | write) ;; *)
  echo "seed-copy.sh: unknown mode: $mode" >&2
  exit 2
  ;;
esac
seed=$(cd "$(dirname "$0")/../seeds" && pwd)/$name || exit 2
case $name in */* | '') seed= ;; esac
if [ ! -f "$seed" ]; then
  echo "seed-copy.sh: no such seed: $name" >&2
  exit 2
fi

case $mode in
check)
  if [ -e "$file" ]; then
    echo present
  else
    echo missing
    exit 1
  fi
  ;;
print)
  cat "$seed"
  ;;
write)
  if [ -e "$file" ]; then
    echo "present, left as is: $file"
  else
    mkdir -p "$(dirname "$file")" && cat "$seed" >"$file" && echo "written: $file" || exit 2
  fi
  ;;
esac
