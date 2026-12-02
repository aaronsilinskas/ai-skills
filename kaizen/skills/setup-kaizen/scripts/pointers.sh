#!/bin/sh
#
# pointers.sh: checks, prints or writes setup-kaizen's two pointers in the
# `## Agent skills` block of AGENTS.md or CLAUDE.md. Run it from the home's
# root, naming the file that holds the block and the home's GitHub repo:
#
#   sh <skill base directory>/scripts/pointers.sh check AGENTS.md <owner>/<repo>
#   sh <skill base directory>/scripts/pointers.sh print AGENTS.md <owner>/<repo>
#   sh <skill base directory>/scripts/pointers.sh write AGENTS.md <owner>/<repo>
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
# prints `written:` or `in step:`. Every other line of the file is kept.

if [ "$#" -ne 3 ]; then
  echo "usage: pointers.sh check|print|write <AGENTS.md or CLAUDE.md> <owner>/<repo>" >&2
  exit 2
fi
mode=$1 file=$2 repo=$3
case $mode in check | print | write) ;; *)
  echo "pointers.sh: unknown mode: $mode" >&2
  exit 2
  ;;
esac
if [ ! -f "$file" ]; then
  echo "pointers.sh: no such file: $file" >&2
  exit 2
fi
seeds=$(cd "$(dirname "$0")/../seeds" && pwd) || exit 2
if [ -f docs/agents/workflow-labels.md ]; then
  wf=$(cat "$seeds/agent-skills-pointers.md")
else
  wf=$(grep -v 'docs/agents/workflow-labels\.md' "$seeds/agent-skills-pointers.md")
fi
it=$(cat "$seeds/issue-tracker-pointer.md")

draft() {
  MODE=$1 WF=$wf IT=$it REPO=$repo awk '
    function blank(s) { return s ~ /^[ \t]*$/ }
    # The last line of the subsection headed at line h, trailing blanks aside.
    function last(h,  k) {
      for (k = h + 1; k < e && L[k] !~ /^### /; k++) ;
      for (k--; k > h && blank(L[k]); k--) ;
      return k
    }
    function text(a, b,  k, t) {
      t = L[a]
      for (k = a + 1; k <= b; k++) t = t "\n" L[k]
      return t
    }
    { L[++n] = $0 }
    END {
      for (s = 1; s <= n && L[s] !~ /^## Agent skills[ \t]*$/; s++) ;
      if (s > n) exit 3
      for (e = s + 1; e <= n && L[e] !~ /^## /; e++) ;
      wf = ENVIRON["WF"]
      it = ENVIRON["IT"]
      p = index(it, "<owner>/<repo>")
      if (p) it = substr(it, 1, p - 1) ENVIRON["REPO"] substr(it, p + 14)
      for (k = s + 1; k < e; k++) {
        if (L[k] ~ /^### kaizen workflows[ \t]*$/ && !ws) { ws = k; wl = last(k) }
        if (L[k] ~ /^### Issue tracker[ \t]*$/ && !is) { is = k; il = last(k) }
      }
      for (lb = e - 1; lb > s && blank(L[lb]); lb--) ;
      if (ENVIRON["MODE"] == "check") {
        print "### kaizen workflows: " (!ws ? "missing" : text(ws, wl) == wf ? "in step" : "differs")
        print "### Issue tracker: " (!is ? "absent, nothing to change" : text(is, il) == it ? "in step" : "differs")
        exit ((ws && text(ws, wl) == wf && (!is || text(is, il) == it)) ? 0 : 1)
      }
      for (k = 1; k <= n; k++) {
        if (k == ws) { print wf; k = wl }
        else if (k == is) { print it; k = il }
        else print L[k]
        if (!ws && k == lb) {
          print ""
          print wf
          if (e <= n) print ""
          k = e - 1
        }
      }
    }' "$file"
}

case $mode in
check)
  draft check
  rc=$?
  ;;
print)
  draft print
  rc=$?
  ;;
write)
  tmp=$(mktemp) || exit 2
  draft write >"$tmp"
  rc=$?
  if [ "$rc" -eq 0 ]; then
    if cmp -s "$tmp" "$file"; then
      echo "in step: $file"
    else
      cat "$tmp" >"$file" && echo "written: $file" || rc=2
    fi
  fi
  rm -f "$tmp"
  ;;
esac
if [ "$rc" -eq 3 ]; then
  echo "pointers.sh: no ## Agent skills block in $file" >&2
  exit 2
fi
exit "$rc"
