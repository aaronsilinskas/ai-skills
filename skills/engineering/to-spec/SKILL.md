---
name: to-spec
description: "Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed."
disable-model-invocation: true
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

Synthesize a spec from the current conversation and the codebase. Take what is already settled as given: the only question to ask the user is the seam check in step 2.

If the user passes a reference, fetch it and read its full body and comments. For a `/wayfinder` map, also read the resolution comment of every ticket under its "Decisions so far": the map holds only the gists.

The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-skills`.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching. Before the spec deletes or moves something, search the repo for its name and settle every use.

2. Sketch the seams at which the feature will be tested. Prefer an existing seam to a new one, take the highest seam possible, and use as few as you can: the ideal is one. Show them to the user, and wait for their agreement before you write the spec.

3. Write the spec using the template below, then publish it to the project issue tracker with the `ready-for-agent` triage label. It needs no further triage.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A numbered list of user stories that covers every behaviour the user settled, and no others. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Name modules and interfaces rather than file paths or code snippets, which go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline its decision-rich parts within the relevant decision, and note briefly that it came from a prototype.

## Testing Decisions

A list of testing decisions that were made. Include:

- The seams agreed with the user, and what is tested at each
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
