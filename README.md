# Agent Skills

[Agent Skills](https://agentskills.io/) for building software with a coding agent. They take an idea from an interview to a spec, tickets, tested code and a reviewed pull request. Around that flow, they add quality bars for production code and tests, a push-back pass on comments, rules for embedded Python on constrained hardware, and a quick way to park an idea as an issue. A few more help with other work, such as writing an article.

Most of the skills are [Matt Pocock's](https://github.com/mattpocock/skills) work, copied here under his MIT license; each one names him as its author. Huge thanks to Matt for the foundation.

The repo also hosts two Claude Code plugins, which don't need the skills.

## Quick start

From your project's root, install the skills, taking every one when asked:

```bash
npx skills add aaronsilinskas/ai-skills
```

Then, in your agent, run `/setup-skills` once. It writes the project config the skills read (an `## Agent skills` block and `docs/agents/`), and creates the triage, `idea` and `wayfinder` labels on GitHub or GitLab.

To try it, ask the agent to review a file you just changed against `code-quality`, and it reports findings against your project's own glossary, ADRs and standards files. Or type `/to-idea` followed by a sentence about something you noticed. It files that as an `idea`-labeled issue in your tracker.

## Skills

*Invoked by:* "You" means the skill runs only when you type it (`/to-idea`). "You or model" means the agent can also pick it up on its own from its description.

### Engineering

| Skill | Invoked by | What it does |
| --- | --- | --- |
| [code-quality](skills/engineering/code-quality/SKILL.md) | You or model | A language-neutral review bar for production code: readability, right-sized optimization, public-API discipline, type coverage. It judges against the project's `GLOSSARY.md`, ADRs and standards files. |
| [code-review](skills/engineering/code-review/SKILL.md) | You or model | Reviews the changes since a commit, branch or tag along four axes, in parallel subagents: does it follow the project's standards and the `code-quality`, `test-quality` and `comments-backpressure` bars, does it do what the issue or spec asked for, does it do that when it runs, and does it introduce bugs. |
| [codebase-design](skills/engineering/codebase-design/SKILL.md) | You or model | A shared vocabulary for designing deep modules: a lot of behaviour behind a small interface, at a clean seam, testable through that interface. |
| [comments-backpressure](skills/engineering/comments-backpressure/SKILL.md) | You or model | Makes the code carry its own intent. Each comment is sorted into remove, design change, test, ADR or keep, and only a non-obvious why survives. It carries section-banners and work-tracking commit hooks that refuse banner comments and work-tracking references in comments, and a prose-marks hook that refuses em dashes and curly quotes in Markdown. |
| [diagnosing-bugs](skills/engineering/diagnosing-bugs/SKILL.md) | You or model | A diagnosis loop for hard bugs and performance regressions. It first builds a check that fails on this bug, then narrows it down, fixes it and adds a regression test. |
| [domain-modeling](skills/engineering/domain-modeling/SKILL.md) | You or model | Builds and sharpens a project's domain model: challenges fuzzy terms, and updates `GLOSSARY.md` and ADRs as decisions are made. |
| [embedded-python](skills/engineering/embedded-python/SKILL.md) | You or model | Rules for CircuitPython, MicroPython and other constrained hardware, where allocations and GC pauses matter: no allocation on hot paths, mutate in place, plain loops, runtime-safe typing. The agent applies them while writing the code, not only at review. Name the skill in your project's `AGENTS.md` or `CODING_STANDARDS.md`, so that `code-review` applies it. |
| [grill-with-docs](skills/engineering/grill-with-docs/SKILL.md) | You | Interviews you about a plan until it is sharp, and records the terms and decisions in `GLOSSARY.md` and ADRs as you go. |
| [guide-me](skills/engineering/guide-me/SKILL.md) | You | Asks what you want to do, then names the one skill to use next and says why. Start here when you don't know which skill fits. |
| [implement](skills/engineering/implement/SKILL.md) | You | Builds the work in a spec or a set of tickets, test-first with `tdd`, and reviews it with `code-review`. Opens a pull request, unless `implement-spec` is running it. |
| [implement-spec](skills/engineering/implement-spec/SKILL.md) | You | Builds a whole spec on one integration branch, running subagents in parallel on the tickets that are ready. |
| [improve-codebase-architecture](skills/engineering/improve-codebase-architecture/SKILL.md) | You | Scans a codebase for modules worth deepening, shows them in an HTML report, then interviews you about the one you pick. |
| [pr](skills/engineering/pr/SKILL.md) | You or model | Shapes a pull request's body: the smallest visual that makes the change clear, before and after evidence, and how dangerous the merge is. |
| [prototype](skills/engineering/prototype/SKILL.md) | You or model | Builds a throwaway prototype to answer a design question, about state and logic or about what a UI should look like. |
| [research](skills/engineering/research/SKILL.md) | You or model | Investigates a question against primary sources in a background agent, and leaves a cited Markdown file in the repo. |
| [retro](skills/engineering/retro/SKILL.md) | You | Looks back over a session and suggests improvements to the agent's environment: checks, standards, docs and tooling. |
| [setup-skills](skills/engineering/setup-skills/SKILL.md) | You | Sets a project up for the engineering skills: its issue tracker, the labels the skills use and domain docs. Run it once per project, before the others. |
| [tdd](skills/engineering/tdd/SKILL.md) | You or model | Test-driven development with a red-green loop, one vertical slice at a time. |
| [test-quality](skills/engineering/test-quality/SKILL.md) | You or model | A quality bar for the tests themselves (naming, one behavior per test, coverage traced to guarantees) plus per-language mocking guides. `tdd` owns the red-green loop; this is the review pass. |
| [to-idea](skills/engineering/to-idea/SKILL.md) | You | Captures a discovery as a lightweight `idea`-labeled issue: a stub to come back to, not a spec. It reads the label from the project's triage-labels doc. |
| [to-spec](skills/engineering/to-spec/SKILL.md) | You | Turns the current conversation into a spec and publishes it to your issue tracker. |
| [to-tickets](skills/engineering/to-tickets/SKILL.md) | You | Breaks a plan, a spec or the conversation into small end-to-end tickets, each naming the tickets that block it. |
| [triage](skills/engineering/triage/SKILL.md) | You | Moves issues and outside PRs through a set of triage roles, and writes briefs an agent can work from. |
| [wayfinder](skills/engineering/wayfinder/SKILL.md) | You | Plans work too big for one session as a map of decision tickets on your issue tracker, and resolves them one at a time. |
| [wizard](skills/engineering/wizard/SKILL.md) | You or model | Generates an interactive bash wizard that walks you through steps only a person can do, such as setting up credentials or a one-off migration. |

### Productivity

| Skill | Invoked by | What it does |
| --- | --- | --- |
| [grill-me](skills/productivity/grill-me/SKILL.md) | You | Interviews you about a plan or design until every open question is settled. It saves nothing, so it suits work with no repo. |
| [grilling](skills/productivity/grilling/SKILL.md) | You or model | The interview itself, which `grill-me`, `grill-with-docs` and other skills run. |
| [handoff](skills/productivity/handoff/SKILL.md) | You | Compacts the conversation into a document another agent can pick up from. |
| [teach](skills/productivity/teach/SKILL.md) | You | Teaches you a skill or concept over several sessions, with the current directory as the workspace. |
| [to-questionnaire](skills/productivity/to-questionnaire/SKILL.md) | You | Turns a decision you can't fully answer into a questionnaire for someone who can. |
| [wait-what](skills/productivity/wait-what/SKILL.md) | You | For a message that didn't land: the agent explains it again in plain English, with the context you were missing. |
| [writing-for-agents](skills/productivity/writing-for-agents/SKILL.md) | You or model | How to write documents that agents read: skills, `AGENTS.md`, `CLAUDE.md` and the docs they point to. |

### Misc

| Skill | Invoked by | What it does |
| --- | --- | --- |
| [air-quality-data](skills/misc/air-quality-data/SKILL.md) | You or model | Fetches and compares live AQI and pollutant readings (PM2.5, PM10) from EPA AirNow, PurpleAir, IQAir and OpenAQ through bundled scripts. |
| [scaffold-exercises](skills/misc/scaffold-exercises/SKILL.md) | You or model | Creates the folders and stub readmes for a course's exercises, laid out to pass the `ai-hero-cli` linter, and commits them. |

### Work in progress

These skills are still being vetted, and their behaviour may change.

| Skill | Invoked by | What it does |
| --- | --- | --- |
| [auto-merge](skills/work-in-progress/auto-merge/SKILL.md) | You or model | In a home `setup-home` made, lets a PR merge itself when its risk level allows it. Your agent assesses each PR as low, medium or high risk from its door (how cheap it is to roll back) and its blast radius (the people and systems that could be harmed), rates anything an outsider wrote, or an open "Failed" criterion, as high risk, checks any refactor claim, and comments on the PR when it turns auto-merge on. One line you write in the home's `AGENTS.md` names the highest level each project may auto-merge. |
| [claude-handoff](skills/work-in-progress/claude-handoff/SKILL.md) | You | Hands the conversation to a new Claude Code background agent, which picks up the work at once. |
| [ea](skills/work-in-progress/ea/SKILL.md) | You | Your executive assistant: hand it anything, and it delegates the work to subagents and keeps what it learns in a wiki the next session can read. Ask it what needs you, and it lists the PRs, issues and questions that wait on you across your projects, riskiest first. |
| [feature-backpressure](skills/work-in-progress/feature-backpressure/SKILL.md) | You or model | Holds back feature creep. It weighs a proposed feature's cost against evidence of use before it is built, audits existing features into cut, merge, shrink, measure or keep, and keeps decisions in a per-project ledger. |
| [loop-me](skills/work-in-progress/loop-me/SKILL.md) | You | Interviews you about the recurring work in your life, and writes a spec for each workflow worth delegating. |
| [setup-home](skills/work-in-progress/setup-home/SKILL.md) | You | Makes a repo the home your agent sessions start in: a registry of the projects they work on, folder access to each, and home rules that send agents to the right project's docs and keep the home's private names and paths out of its public repos. It audits an existing home the same way, and registers one more project with `add <path>`. Run it after `/setup-skills`. |
| [writing-beats](skills/work-in-progress/writing-beats/SKILL.md) | You | Builds an article from your raw notes one beat at a time. You pick each next beat from two or three options. |
| [writing-fragments](skills/work-in-progress/writing-fragments/SKILL.md) | You | Interviews you about something you want to write, and collects the good lines and ideas in one file, with no structure yet. |
| [writing-shape](skills/work-in-progress/writing-shape/SKILL.md) | You | Shapes your raw notes into an article, paragraph by paragraph, and questions the order and format as it goes. |

## Install options

- **Keep it current** by running the same `npx skills add` command again. `npx skills update` also works, but it doesn't add skills you don't have yet.
  After an update, run `/setup-home` again in each home, so its home rules match the new seed: a home without the current rules has no leak check.
- **Installed before `setup-skills` or `guide-me`?** Run the install command again to get them. Then run `npx skills remove` (add `-g` for a personal install) and pick the skills they replace, the two with Matt's name in theirs.
- **Already have Matt's skills?** Install only from this repo. All the copies here except `setup-skills` and `guide-me` have the same names as his, so installing from both leaves you with whichever came last. If you have his Claude Code plugin, uninstall it, or his skills show up beside these as `mattpocock-skills:<name>`.
- **Install per project.** A personal install (`-g`, or a skill in `~/.claude/skills`) overrides the same-named project skill in every project on the machine.
- **Take every skill.** Many of them call each other, and installing only some with `-s` hasn't been tested.

## Plugins

Three Claude Code plugins, listed in `.claude-plugin/marketplace.json`. `npx skills` doesn't install them, and they need none of the skills.

| Plugin | What it does |
| --- | --- |
| [agent-progress](plugins/agent-progress/README.md) | Shows what your subagents are doing: a progress bar above the prompt and a live agents panel (`/agent-progress`) with each one's steps, model, context, estimated cost and time. |
| [pr-watch](plugins/pr-watch/README.md) | Tells the session when a pull request it opened gets a comment, a review, a failed check or a conflict, or is merged or closed, so you don't have to pass the news on. `/pr-watch <url>` adds any other. |
| [session-board](plugins/session-board/README.md) | Shows every Claude Code session on the machine from any of them: which are working, which need you, which finished. A band above the prompt, a `/sessions` pane, notifications, and `/sessions go` to jump to a session's Terminal tab. |

Install one from the prompt of a Claude Code terminal session. Answer `y` to add the marketplace, then pick a scope:

```
/plugin install agent-progress --marketplace aaronsilinskas/ai-skills
```

From a shell it's `claude plugin install agent-progress --marketplace aaronsilinskas/ai-skills`. In the desktop app, click + next to the prompt box, then Plugins, Add marketplace with `aaronsilinskas/ai-skills`, then Add plugin.

## Contributing

To change a skill or a plugin, read [CONTRIBUTING.md](CONTRIBUTING.md).
