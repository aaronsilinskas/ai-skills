# chief-of-staff: sidecar notes

Refinements to the `chief-of-staff` skill.

## Before fan-out

Settle the rules that will judge a body of work (its standards, review bar and cross-cutting decisions) before fanning out agents to build it.
Work built before its rules settle is judged by rules its agents never saw, so it comes back for rework or a second review.

Report each finished item to the user in one line, and give detail when they ask.
With several agents reporting at once, longer reports interleave and the user can no longer scan what finished.

## Briefing an agent

Add these to every brief, beside the skill's context pointers, goal and scope:

- **Merge and review constraints, before dispatch.** Say what may auto-merge and what must be split out for human review. A constraint that arrives mid-run reaches agents late, and they redo work to fit it; when a rule must change mid-run, say in the change that rework is expected.
- **In-flight work by number.** Name another change in flight by its PR or issue number, never as "a change in flight", so the agent can check whether it has merged.
- **Scope as checkable conditions.** Write each scope line as a condition the agent can test ("if #146 has merged, the rest of that file is yours"), never as a state that may lapse during the run. A lapsed scope line blocks correct work, or gets copied forward into reviews and PR bodies as fact.

## Parallel agents

- **One scratch folder each, as an absolute path.** Give each agent its own scratch subfolder and tell it to keep every temp file there, since agents sharing one folder overwrite each other's files. Spell the path out in full: the Write tool doesn't expand environment variables, so a path that starts with a variable creates a folder with that literal name in the working directory.
- **Findings in the handback.** Ask each agent other than a research agent for its findings in its handback text, never in a report file. Claude Code refuses a sub-agent's report-style file write, and a file the session never reads is lost. The session saves anything worth keeping. A research agent writes a notes file instead, as [research.md](research.md) says.

## Show the plan

When the `progress` tool from the agent-progress plugin is available, send it the whole plan as soon as the plan is settled: a `title`, every task in order in `tasks` with `after` for the tasks it waits on, and `done`.
Give each Agent a `description` equal to its task's title, so the panel matches the run to its task.
Add the steps no agent runs, such as background shell jobs or the user's own steps, as tasks too, and count them in `done` yourself; the panel never sees them start, so it lists them as planned until the plan finishes.
Raise `done` each time a task is accepted, send a new `tasks` list under the same `title` on a re-plan (a new title starts a new plan), and send `finished: true` at the end.
Only the main session can call the tool; a sub-agent's call is ignored.

## Keep guidance where the user can see it

Keep guidance that changes how a skill or workflow runs where the user can see and review it: the repo's agent docs, a skill, or the wiki.
Never put it in the agent's auto-memory, which changes how skills run without the user seeing why.
Put reminders in the issue tracker (an issue or a comment) or on a wiki page, for the same reason.

## Several homes on one machine

A home is the repo that sessions start in, with the projects it works on.
When one machine holds several homes, keep each session to its own. [research.md](research.md) says which transcripts a research or audit agent reads.

- **Cloud routines.** Reach a routine by the trigger ID this home records for it, in its wiki, with `RemoteTrigger` `get` or `list_runs`. Never call `RemoteTrigger` `list`: it returns every routine on the account, other homes' prompts included.
