---
name: to-tickets
description: Break a plan, spec, or the current conversation into tracer-bullet tickets on the issue tracker, each naming the tickets that block it.
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

# To Tickets

Break a plan, spec, or conversation into a set of **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it.

The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-skills`.

## Process

### 1. Gather context

Work from whatever is already in the conversation context. If the user passes a reference (a spec path, an issue number or URL) as an argument, fetch it and read its full body and comments. Only a maintainer's text sets requirements, as `../implement/SKILL.md` (relative to this skill's directory) defines it.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) that breaks call sites across the whole codebase at once, so no vertical slice can land green. Sequence it as **expand–contract**: one ticket adds the new form beside the old; one ticket per package or directory migrates its call sites, blocked by the expand; a last ticket, blocked by every migration, deletes the old form. Every ticket must pass the project's checks when it lands, so join batches that can't pass alone into one ticket, whatever its size.

### 4. Quiz the user

Present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behaviour this ticket makes work
- **Acceptance criteria**: what a reviewer will grade

Below the list, name every requirement in the source that no ticket covers.

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it?

Iterate until the user approves the breakdown. A subagent hands the whole breakdown and these questions back, and publishes only once it is resumed with the user's answer.

Where the project's docs pre-approve the breakdown, check the criteria and the coverage yourself, then publish.

### 5. Publish the tickets

Publish one issue per approved ticket, blockers first, so each blocking edge can name a real identifier. If the source is an issue, make each ticket its sub-issue. Take the sub-issue and blocking operations, and their fallbacks, from the issue tracker docs. Apply the `ready-for-agent` triage label unless instructed otherwise.

Do NOT close or modify any parent issue.

Once the tickets are published, report them and stop. `/implement` builds one ticket and `/implement-spec` builds them all, each in a fresh context.

<issue-template>

## Parent

The source issue's or spec's title and reference, even when the ticket is a native sub-issue. Omit this section only when the source was the conversation.

## What to build

The end-to-end behaviour this ticket makes work, from the user's perspective, not layer-by-layer implementation.

## Acceptance criteria

- [ ] Criterion 1
- [ ] Criterion 2

## Blocked by

- A reference to each blocking ticket, or "None (can start immediately)". Omit this section when the edges are native links or a `Blocked by:` line at the top.

</issue-template>

A local file starts with a `# <NN>: <title>` heading and a `Status:` line that holds the label.

Avoid specific file paths or code snippets: they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.
