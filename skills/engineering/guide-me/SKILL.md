---
name: guide-me
description: Ask which skill to use next. It asks what you want to do, then names one skill and says why.
argument-hint: "what you want to do (or leave blank to be asked)"
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

# Guide Me

Route the user to the **one** skill to run next.

Start from what they already said, and look up any fact you can. While two paths still fit, ask the one question that tells them apart, then wait for the answer.

Read the chosen skill's `SKILL.md` to check that it fits. Then name it, what to pass it, why it fits, and whether to run it in this session or a new one. Stop there: the user starts it.

## The flow

| Situation | Skill |
| --- | --- |
| No time now, but worth remembering | `/to-idea` |
| A parked idea, to work on now | `/grill-with-docs`, which first checks it is still needed |
| A raw bug report or request | `/triage` |
| A ticket from `/to-tickets` or `/triage` | `/implement` |
| Clearly huge and foggy, or an open `/wayfinder` map | `/wayfinder` |
| A cleared `/wayfinder` map | `/to-spec`, passing the map |
| Something broken and hard to find | `/diagnosing-bugs` |
| Code health | `/improve-codebase-architecture` |
| A build that went badly | `/retro` |
| Any other work, of any size | `/grill-with-docs`, or `/grill-me` with no repo |

A change the user calls tiny goes to `/grill-with-docs` too: its scan finds the real size, hidden dependencies and conflicts with ADRs.

After `/grill-with-docs`:

- **Too big or foggy:** `/wayfinder`, which turns the grilling into its map.
- **Nothing left to decide, and one session of work:** `/implement`.
- **Larger:** `/to-spec`, then `/to-tickets`. Then `/implement` for one ticket at a time, or `/implement-spec` for the whole spec, in parallel on one branch.

## Outside the flow

Only the user can start these:

- `/setup-skills`: once per project, before the skills that use its issue tracker.
- `/wait-what`: the last message didn't land.
- `/to-questionnaire`: someone else holds the answers.
- `/teach`: learn something over several sessions.
- `/writing-fragments`: collect material for an article. Then `/writing-beats` builds it beat by beat, or `/writing-shape` paragraph by paragraph.
- `/loop-me`: specify recurring work to delegate.
- `/setup-home`: make a repo the home for sessions across projects, or add a project to it.
- `/ea`: an assistant that delegates work and remembers what it learns.
- `/handoff` and `/claude-handoff`: see below.

If nothing here fits, choose from the skills whose descriptions you can see, or say that none fits.

## Which session

- `/grill-with-docs` and what follows it share one session, up to `/to-tickets` or a one-session `/implement`: each step needs the reasoning before it.
- Each ticket's `/implement`, each `/implement-spec` and each `/wayfinder` ticket gets a new session.
- `/retro` runs in the session it looks back on.

Otherwise, decide between phases (after the grilling, after the build), not during one. The first that fits wins:

1. The next phase needs this conversation, and there is room: continue.
2. It needs nothing from here: `/clear`.
3. It moves to another tool, directory or person: `/handoff`. To a new Claude Code background agent: `/claude-handoff`.
4. It can run without the user: a subagent.
5. Otherwise: `/compact`, saying what comes next.

During a phase, `/handoff` can split off a side task.

Adapted from [Matt Pocock's flowchart](https://www.youtube.com/watch?v=k2zgcTDq4aQ).
