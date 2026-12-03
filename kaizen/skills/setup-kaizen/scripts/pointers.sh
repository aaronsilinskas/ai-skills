#!/bin/sh
#
# pointers.sh: finds the file that holds the `## Agent skills` block, and
# checks, prints or writes setup-kaizen's two pointers in it. Run it from the
# home's root; find takes no other argument, and the other modes name the
# file that holds the block and the home's GitHub repo:
#
#   sh <skill base directory>/scripts/pointers.sh find
#   sh <skill base directory>/scripts/pointers.sh check AGENTS.md <owner>/<repo>
#   sh <skill base directory>/scripts/pointers.sh print AGENTS.md <owner>/<repo>
#   sh <skill base directory>/scripts/pointers.sh write AGENTS.md <owner>/<repo>
#   sh <skill base directory>/scripts/pointers.sh write AGENTS.md <owner>/<repo> <edited draft>
#
# find prints `block: <file>` for each of AGENTS.md and CLAUDE.md that holds
# the block, a CLAUDE.md that links to AGENTS.md counting once as AGENTS.md,
# or `block: none` (and exits 1) when neither does. An absent file holds none.
#
# The pointers are the `### kaizen workflows` subsection, from
# seeds/agent-skills-pointers.md without its workflow-labels.md line when
# docs/agents/workflow-labels.md is absent, and the `### Issue tracker`
# subsection, from seeds/issue-tracker-pointer.md with <owner>/<repo> filled
# in. The block runs from its `## Agent skills` line to the next `## ` heading,
# and a subsection from its `### ` heading to the next `### ` or `## ` heading,
# its trailing blank lines aside.
#
# check prints one line per pointer: `missing`, `differs` or `in step` for
# kaizen workflows, and `differs`, `in step` or `absent, nothing to change` for
# the issue tracker; it exits 1 when the file needs a write. print prints the
# whole file as the write would leave it, so `print ... | diff -u <file> -`
# shows the draft. write writes that draft in place, through any link, and
# prints `written:` or `in step:`. Every other line of the file is kept. Given
# an edited draft, a file holding print's output as the user edited it, write
# writes that file's content instead.

. "$(dirname "$0")/lib.sh"

usage() {
  echo "usage: pointers.sh find | pointers.sh check|print|write <AGENTS.md or CLAUDE.md> <owner>/<repo> | pointers.sh write <file> <owner>/<repo> <edited draft>" >&2
  exit 2
}

holds_block() {
  [ -f "$1" ] && grep -q '^## Agent skills[[:space:]]*$' "$1"
}

if [ "$1" = find ]; then
  [ "$#" -eq 1 ] || usage
  found=
  if holds_block AGENTS.md; then
    echo "block: AGENTS.md"
    found=1
  fi
  if holds_block CLAUDE.md && ! { [ -f AGENTS.md ] && [ CLAUDE.md -ef AGENTS.md ]; }; then
    echo "block: CLAUDE.md"
    found=1
  fi
  [ -n "$found" ] && exit 0
  echo "block: none"
  exit 1
fi

[ "$#" -eq 3 ] || { [ "$#" -eq 4 ] && [ "$1" = write ]; } || usage
mode=$1 file=$2 repo=$3 edited=${4:-}
need_mode pointers.sh "$mode" check print write
if [ ! -f "$file" ]; then
  echo "pointers.sh: no such file: $file" >&2
  exit 2
fi
if [ -n "$edited" ]; then
  if [ ! -f "$edited" ]; then
    echo "pointers.sh: no such file: $edited" >&2
    exit 2
  fi
  write_draft "$edited" "$file"
  exit
fi
if [ -f docs/agents/workflow-labels.md ]; then
  wf_seed=$(cat "$seeds_dir/agent-skills-pointers.md")
else
  wf_seed=$(grep -v 'docs/agents/workflow-labels\.md' "$seeds_dir/agent-skills-pointers.md")
fi
it_seed=$(fill '<owner>/<repo>' "$repo" <"$seeds_dir/issue-tracker-pointer.md")

draft() {
  MODE=$1 WF=$wf_seed IT=$it_seed awk '
    function blank(s) { return s ~ /^[ \t]*$/ }
    # The last line of the subsection headed at line head, trailing blanks aside.
    function last(head,  k) {
      for (k = head + 1; k < block_end && lines[k] !~ /^### /; k++) ;
      for (k--; k > head && blank(lines[k]); k--) ;
      return k
    }
    function text(first, final,  k, t) {
      t = lines[first]
      for (k = first + 1; k <= final; k++) t = t "\n" lines[k]
      return t
    }
    { lines[++n] = $0 }
    END {
      for (block_start = 1; block_start <= n && lines[block_start] !~ /^## Agent skills[ \t]*$/; block_start++) ;
      if (block_start > n) exit 3
      for (block_end = block_start + 1; block_end <= n && lines[block_end] !~ /^## /; block_end++) ;
      wf = ENVIRON["WF"]
      it = ENVIRON["IT"]
      for (k = block_start + 1; k < block_end; k++) {
        if (lines[k] ~ /^### kaizen workflows[ \t]*$/ && !wf_head) { wf_head = k; wf_last = last(k) }
        if (lines[k] ~ /^### Issue tracker[ \t]*$/ && !it_head) { it_head = k; it_last = last(k) }
      }
      for (block_last = block_end - 1; block_last > block_start && blank(lines[block_last]); block_last--) ;
      if (ENVIRON["MODE"] == "check") {
        wf_ok = wf_head && text(wf_head, wf_last) == wf
        it_ok = !it_head || text(it_head, it_last) == it
        print "### kaizen workflows: " (!wf_head ? "missing" : wf_ok ? "in step" : "differs")
        print "### Issue tracker: " (!it_head ? "absent, nothing to change" : it_ok ? "in step" : "differs")
        exit ((wf_ok && it_ok) ? 0 : 1)
      }
      for (k = 1; k <= n; k++) {
        if (k == wf_head) { print wf; k = wf_last }
        else if (k == it_head) { print it; k = it_last }
        else print lines[k]
        if (!wf_head && k == block_last) {
          print ""
          print wf
          if (block_end <= n) print ""
          k = block_end - 1
        }
      }
    }' "$file"
}

case $mode in
check | print)
  draft "$mode"
  rc=$?
  ;;
write)
  tmp=$(mktemp) || exit 2
  trap 'rm -f "$tmp"' EXIT
  draft write >"$tmp"
  rc=$?
  [ "$rc" -eq 0 ] && { write_draft "$tmp" "$file" || rc=2; }
  ;;
esac
if [ "$rc" -eq 3 ]; then
  echo "pointers.sh: no ## Agent skills block in $file" >&2
  exit 2
fi
exit "$rc"
