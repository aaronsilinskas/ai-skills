# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues, in the GitHub repo its page in `projects/` names.
Every issue operation follows the issue conventions of the `kaizen-workflows` skill, so load that skill before creating, reading, listing, linking, labelling, commenting on or closing an issue.
Its `issue-conventions.md` gives each command, and says what to do when a skill says "publish to the issue tracker" or "fetch the relevant ticket".
`kaizen issue publish` takes the place of `gh issue create`: it runs the leak check and checks each label before it files the issue.

## Pull requests as a triage surface

**PRs as a request surface: <flag>.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

When set to `yes`, PRs run through the same labels and states as issues, using the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number>`, then `gh pr view <number> --comments` (off a TTY, `--comments` prints only the comments, not the body), and `gh pr diff <number>` for the diff.
- **List external PRs for triage**: `gh api --paginate 'repos/{owner}/{repo}/pulls?state=open' --jq '.[] | select(.author_association | IN("OWNER","MEMBER","COLLABORATOR") | not) | {number, title, author: .user.login, author_association, labels: [.labels[].name]}'`.
- **Comment / label / close**: `gh pr comment`, `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

GitHub shares one number space across issues and PRs, so a bare `#42` may be either: resolve with `gh pr view 42` and fall back to `kaizen issue show 42`.
