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

Start from what they already said, and look up any fact you can. If they said nothing, ask what they want to do. While two paths still fit, ask one question that tells them apart, and wait.

Check the fit in the chosen skill's `../<skill>/SKILL.md`, relative to this skill's folder. Then say which skill, why, what to pass it, and whether to run it in this session or a new one. Stop there: the user starts it.

## The flow

For a change to a project, from idea to build. The first row that fits wins. A job with no row here, such as a review, research or a prototype, is [outside the flow](#outside-the-flow).

| Situation | Skill |
| --- | --- |
| No time now, but worth remembering | `/to-idea` |
| A parked idea, to work on now | `/grill-with-docs` |
| A raw bug report or request that came in, or one whose reporter has replied | `/triage`, once it is in the tracker |
| One ticket from `/to-tickets`, or one `/triage` marked ready for an agent | `/implement` |
| A spec with no tickets | `/to-tickets` |
| A spec with tickets | `/implement` for one ticket, or `/implement-spec` for all of them on one branch |
| Clearly huge and foggy, or a `/wayfinder` map with decisions left | `/wayfinder` |
| A cleared `/wayfinder` map | `/to-spec`, passing the map |
| Something broken or slow, and hard to find | `/diagnosing-bugs` |
| Code that is hard to change or test, with no fix chosen yet | `/improve-codebase-architecture` |
| A session to learn from, such as a build that went badly | `/retro` |
| Any other change or plan | `/grill-with-docs`, or `/grill-me` with no repo |

A change the user calls tiny goes to `/grill-with-docs` too: only its scan shows the real size.

After `/grill-with-docs`, or the grilling in `/improve-codebase-architecture`:

- **Decisions left that this session can't settle:** `/wayfinder`, in the same session, so its map starts from what the grilling settled.
- **Nothing left to decide, and one session of work:** `/implement`.
- **Nothing left to decide, but larger:** `/to-spec`, then `/to-tickets`, then as a spec with tickets.

## Outside the flow

Only the user can start these, so you can't see their descriptions:

- `/setup-skills`: once per project, before the skills that use its issue tracker.
- `/wait-what`: the last message didn't land.
- `/to-questionnaire`: someone else holds the answers.
- `/teach`: learn something over several sessions.
- `/writing-fragments`: collect material for an article. `/writing-beats` then builds it beat by beat, or `/writing-shape` by paragraph.
- `/loop-me`: specify recurring work to delegate.
- `/setup-home`: one repo to start every project's sessions in, a [home repo](https://www.aihero.dev/the-home-repo-pattern).
- `/ea`: an assistant for long sessions. It keeps several tasks moving, even ones that depend on each other, by delegating to subagents, and it remembers. Ask it what needs you for one list of the PRs, issues and questions that wait on you across your projects.
- `/handoff`, `/claude-handoff`: move the work elsewhere (see [Which session](#which-session)).

For any other job, choose from the descriptions you can see, or say that none fits.

## Which session

- In a home repo, which has a `projects/` folder and a `## Home` section in its `AGENTS.md` or `CLAUDE.md`, start every session with `/ea`, then run the chosen skill in it. There, a subagent can stand in for a new session when the work doesn't need the user.
- `/grill-with-docs` and what follows it share one session, up to `/to-tickets` or a one-session `/implement`: each step needs the reasoning before it. If it runs out of room (about 400k tokens on recent Opus models, past which they reason worse), `/compact` between steps.
- Each ticket's `/implement`, each `/implement-spec` and each `/wayfinder` ticket gets a new session.
- `/retro` runs in the session it looks back on, or in another if the user names that session.

Between any other two phases, such as the build and the QA, the first that fits wins:

1. The next phase moves to another tool, directory or person: `/handoff`. To a new Claude Code background agent: `/claude-handoff`.
2. It needs this conversation, and there is room: continue.
3. It needs nothing from here: `/clear`.
4. It can run without the user: a subagent.
5. Otherwise: `/compact`, saying what comes next.

During a phase, continue, or split work off to a subagent or with `/handoff`.

Adapted from [Matt Pocock's flowchart](https://www.youtube.com/watch?v=k2zgcTDq4aQ).
