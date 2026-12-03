#!/bin/sh
#
# end-report.sh: reads what setup-kaizen's end report lists from git. Run it
# from anywhere in the home's repo, after the leak check:
#
#   sh <skill base directory>/scripts/end-report.sh
#
# It prints typed lines, each kind in this order, and nothing for a kind with
# no entry:
#
#   pending: <file> (intent-to-add)   a file marked intent-to-add (git add -N)
#   pending: <file> (modified)        a tracked setup file, modified and uncommitted:
#                                     kaizen.toml, .claude/settings.json,
#                                     .pre-commit-config.yaml, AGENTS.md, CLAUDE.md,
#                                     or one under docs/agents/ or projects/
#   switch: keep, on <branch>         the commit needs a new branch: HEAD is on
#                                     the default branch, or detached
#   switch: leave out, on <branch>    HEAD is on another branch already
#   not searched: <path>              an untracked file the leak check skips, a
#                                     wholly untracked folder on one line, but
#                                     .claude/ file by file, its skills/ aside
#   skill install: <path>             an untracked .agents/, .claude/skills/ or
#                                     skills-lock.json
#
# The switch line prints only when a pending line does. The default branch
# comes from gh, or from origin's HEAD when gh can't say; with neither, the
# line reads `switch: keep, default branch unknown`.

if [ "$#" -ne 0 ]; then
  echo "usage: end-report.sh" >&2
  exit 2
fi
root=$(git rev-parse --show-toplevel) || exit 2
cd "$root" || exit 2

added=$(git diff --name-only --diff-filter=A) || exit 2
modified=$(git diff --name-only --diff-filter=M -- kaizen.toml .claude/settings.json .pre-commit-config.yaml AGENTS.md CLAUDE.md docs/agents projects) || exit 2
[ -z "$added" ] || printf '%s\n' "$added" | sed 's/.*/pending: & (intent-to-add)/'
[ -z "$modified" ] || printf '%s\n' "$modified" | sed 's/.*/pending: & (modified)/'

if [ -n "$added$modified" ]; then
  branch=$(git branch --show-current)
  default=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null) ||
    default=
  if [ -z "$default" ]; then
    default=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##')
  fi
  if [ -z "$branch" ]; then
    echo "switch: keep, on a detached HEAD"
  elif [ -z "$default" ]; then
    echo "switch: keep, default branch unknown"
  elif [ "$branch" = "$default" ]; then
    echo "switch: keep, on $branch"
  else
    echo "switch: leave out, on $branch"
  fi
fi

{
  git ls-files --others --exclude-standard --directory -- . ':!.agents' ':!.claude' ':!skills-lock.json'
  git ls-files --others --exclude-standard -- .claude ':!.claude/skills'
} | sed 's/^/not searched: /'
git ls-files --others --exclude-standard --directory -- .agents .claude/skills skills-lock.json |
  sed 's/^/skill install: /'
