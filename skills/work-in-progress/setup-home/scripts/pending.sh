#!/bin/sh
# Lists what the end report's commit block and skill installs need, from the
# current directory, the home's root, as typed lines:
#   "pending: <file>"      each setup file that is uncommitted or untracked:
#                          under projects/ or docs/agents/, .claude/settings.json,
#                          .gitignore, AGENTS.md or CLAUDE.md
#   "pending, with /setup-matt-pocock-skills output: <file>"
#                          in place of "pending: <file>" for a pending file
#                          that skill wrote or added to: its
#                          docs/agents/issue-tracker.md, triage-labels.md and
#                          domain.md, and an AGENTS.md or CLAUDE.md holding a
#                          ## Agent skills line that HEAD's copy lacks
#   "pending: none"        when there is none
#   "branch: keep the git switch: on <branch or a detached HEAD>"
#   "branch: leave out the git switch: on <branch>"
#                          only with a pending file; leave it out on a branch
#                          other than the repo's default one, which gh repo
#                          view names, or else origin/HEAD; with neither,
#                          it says keep
#   "untracked install: <path>"
#                          each untracked .agents/, .claude/skills/ or
#                          skills-lock.json, a folder on one line
#
# Usage: sh pending.sh

if [ $# -ne 0 ]; then
  echo "usage: sh pending.sh" >&2
  exit 2
fi
files=$(git status --porcelain --untracked-files=all -- projects .claude/settings.json .gitignore AGENTS.md CLAUDE.md docs/agents |
  sed -e 's/^...//' -e 's/.* -> //') || exit 1
if [ -z "$files" ]; then
  echo "pending: none"
else
  printf '%s\n' "$files" | while IFS= read -r f; do
    case "$f" in
      docs/agents/issue-tracker.md | docs/agents/triage-labels.md | docs/agents/domain.md) from=y ;;
      AGENTS.md | CLAUDE.md)
        from=n
        if grep -q '^## Agent skills[[:space:]]*$' "$f" 2>/dev/null &&
          ! git show "HEAD:$f" 2>/dev/null | grep -q '^## Agent skills[[:space:]]*$'; then
          from=y
        fi
        ;;
      *) from=n ;;
    esac
    if [ "$from" = y ]; then
      echo "pending, with /setup-matt-pocock-skills output: $f"
    else
      echo "pending: $f"
    fi
  done
  branch=$(git branch --show-current)
  default=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null) ||
    default=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##')
  if [ -n "$branch" ] && [ -n "$default" ] && [ "$branch" != "$default" ]; then
    echo "branch: leave out the git switch: on $branch"
  else
    echo "branch: keep the git switch: on ${branch:-a detached HEAD}"
  fi
fi
git ls-files --others --exclude-standard --directory -- .agents .claude/skills skills-lock.json |
  sed 's/^/untracked install: /'
