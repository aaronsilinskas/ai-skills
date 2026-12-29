# pr-watch

Claude opens a pull request, you review it, and then you have to go back to the session and say so.
pr-watch tells the session itself: when a pull request it opened gets a comment, a review, a failed check or a conflict, or is merged or closed, Claude gets a message and can act on it.
Nothing polls, and a session with no news is left alone.

## Install

You need [`gh`](https://cli.github.com) with the `gh event listen` command (2.108.0 has it), signed in to github.com.
From the prompt of a Claude Code terminal session:

```
/plugin install pr-watch --marketplace aaronsilinskas/ai-skills
```

Answer `y` to add the marketplace, then pick a scope.
From then on, each pull request the session opens with `gh pr create` is watched until it is merged or closed.

## What it watches

- **Pull requests this session opens**, its subagents' included. It never picks up your other open pull requests, so two sessions don't act on the same one.
- **Any other you name**: `/pr-watch <url>` adds one, and reports what happens to it from then on. `/pr-watch` lists the watched ones, and `/pr-watch stop <url>` drops one.

## What Claude is told

| On GitHub | In the session |
| --- | --- |
| A comment, review or inline comment by an owner, member or collaborator | Its link and text |
| A comment by anyone else | That somebody commented, and the link for you, without the text |
| A failed check | Its name and link, once for each run |
| Every check passing, after a failure | One line |
| A new conflict with the base branch | One line |
| A merge or a close | One line, with the review threads still unresolved; the watch ends |

Checks that pass and comments the session posted itself stay silent.
Each message says that the plugin wrote it and not you, asks Claude to read the pull request first, and tells it never to merge because of the message.
A message waits until the session is idle.
If you stopped Claude with Esc, it waits until your next prompt has been answered.

## How it works

For each pull request the plugin runs one `gh event listen` process.
An event only means "look now": a few seconds later the plugin reads the pull request with `gh api` and compares it with what it last saw, so one that arrives twice does no harm.
It also looks after each reconnect, and starts a new listener every 4 hours, so an event GitHub lost turns up then at the latest.
The processes end with the session.

If listening fails (an old `gh`, or an account without access to events), a notification says so once and the plugin leaves that pull request alone. `/pr-watch <url>` tries again.

## Your comments and Claude's

Both are posted under your GitHub login, so the plugin tells them apart by the session's own commands.
A comment is Claude's when its id was in the output of a `gh pr comment`, `gh issue comment` or `gh api` call that posted it, at the time it was posted.
`gh pr review` prints no id, so a review is Claude's when it is the only one submitted under your login while that command ran.

When in doubt, the plugin reports the comment. Claude is told about one of its own if:

- the command hid its output, ran in the background, or also listed comments (`gh pr view`, a reading `gh api` call);
- it was posted by a script, an MCP server or another session.

One of yours is missed only if you submit a review in the seconds a `gh pr review` of Claude's runs and fails.

## Limits

- It follows `gh pr create` run through the Bash tool in the foreground. Add a pull request opened any other way with `/pr-watch <url>`.
- An edited comment and a resolved thread are not news.
- GitHub sends no event for a commit status, the older kind of check some CI services use. One that fails is reported at the next look.
- It looks at the last 100 comments, reviews and review threads, and the first 100 checks.
- `/clear`, or resuming a session later, starts with no pull request watched.
