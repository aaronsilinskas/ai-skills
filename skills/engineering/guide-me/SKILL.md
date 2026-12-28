---
name: guide-me
description: Say what you want to do, and get the one skill to use next and why.
argument-hint: "what you want to do (or leave blank to be asked)"
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

# Guide Me

Route the user to the **one** skill to run next.

Start from what they already said, and look up any fact you can. If they said nothing, ask what they want to do. While two paths still fit, ask the one question that tells them apart, then wait for the answer.

Read the chosen skill's `SKILL.md` to check that it fits. Then name it, what to pass it, why it fits, and whether to run it in this session or a new one. Stop there: the user starts it.

## The flow

For work on a project. Anything else is under [Outside the flow](#outside-the-flow).

| Situation | Skill |
| --- | --- |
| No time now, but worth remembering | `/to-idea` |
| A parked idea, to work on now | `/grill-with-docs` |
| A raw bug report or request in the tracker, usually someone else's | `/triage` |
| A ticket from `/to-tickets` or `/triage` | `/implement` |
| A spec with no tickets | `/to-tickets` |
| A spec with tickets | `/implement` for one ticket at a time, or `/implement-spec` for all of them, in parallel on one branch |
| Clearly huge and foggy, or an open `/wayfinder` map | `/wayfinder` |
| A cleared `/wayfinder` map | `/to-spec`, passing the map |
| Something broken or slow, with a cause that is hard to find | `/diagnosing-bugs` |
| Code health | `/improve-codebase-architecture` |
| A build that went badly | `/retro` |
| Any other change or plan, of any size | `/grill-with-docs`, or `/grill-me` with no repo |

A change the user calls tiny goes to `/grill-with-docs` too: only its scan shows the real size.

After `/grill-with-docs`:

- **Too big or foggy:** `/wayfinder`, in the same session, so its map starts from what the grilling settled.
- **Nothing left to decide, and one session of work:** `/implement`.
- **Larger:** `/to-spec`, then `/to-tickets`, then build it as a spec with tickets.

## Outside the flow

You can't see the descriptions of these, since only the user can start them:

- `/setup-skills`: once per project, before the skills that use its issue tracker.
- `/wait-what`: the last message didn't land.
- `/to-questionnaire`: someone else holds the answers.
- `/teach`: learn something over several sessions.
- `/writing-fragments`: collect material for an article. Then `/writing-beats` builds it beat by beat, or `/writing-shape` paragraph by paragraph.
- `/loop-me`: specify recurring work to delegate.
- `/setup-home`: make a repo the home for sessions across projects, or add a project to it.
- `/ea`: an assistant that delegates work and remembers what it learns.
- `/handoff`, `/claude-handoff`: move the work elsewhere, as [Which session](#which-session) says.

For other needs, such as a review or research, choose from the skills whose descriptions you can see, or say that none fits.

## Which session

- `/grill-with-docs` and what follows it share one session, up to `/to-tickets` or a one-session `/implement`: each step needs the reasoning before it. If the session runs out of room, `/compact` between steps.
- Each ticket's `/implement`, each `/implement-spec` and each `/wayfinder` ticket gets a new session.
- `/retro` runs in the session it looks back on, or in another if the user names that session.

Otherwise, decide between phases (after the grilling, after the build), not during one. The first that fits wins:

1. The next phase needs this conversation, and there is room: continue.
2. It needs nothing from here: `/clear`.
3. It moves to another tool, directory or person: `/handoff`. To a new Claude Code background agent: `/claude-handoff`.
4. It can run without the user: a subagent.
5. Otherwise: `/compact`, saying what comes next.

During a phase, `/handoff` can split off a side task.

Adapted from [Matt Pocock's flowchart](https://www.youtube.com/watch?v=k2zgcTDq4aQ).
