---
name: to-idea
description: Park a discovery or new idea as a short issue to revisit later, without derailing the current task. A quick stub, not a fleshed-out spec.
argument-hint: "the idea to capture (or leave blank to pull it from the conversation)"
disable-model-invocation: true
---

# To Idea

Capture a discovery or new idea as an issue so it isn't lost, without stopping to flesh it out. This is deliberately a **stub, not a spec**: just enough to remember the idea and why it mattered, so a future session can pick it up.

Synthesize what's already known from the conversation, with no investigation, publish, and return to the original work.

The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-skills`.

`idea` is a role, like the triage roles. Use the label the vocabulary maps it to, or `idea` if it maps none.

## Process

1. **Draft a short issue.**
   - **Title:** a concise, recognizable summary of the idea.
   - **Body:** 2 to 4 sentences. Say what the idea is, what triggered it (the discovery or context it came out of), why it matters, and the one question to settle first. Link the issues, PRs, or discussions already in the conversation by number or URL instead of restating them. Use the project's domain glossary vocabulary. Describe things by concept rather than by file path or code snippet, which go stale.

2. **Publish it** to the project issue tracker, using the issue tracker docs you were given, with exactly one label: the one resolved for the `idea` role. An idea is a raw parking-lot entry, not a triaged or specified task.

3. **Report** the issue URL, and tell the user to run `/grill-with-docs` when they revisit it: the project may have changed enough by then to drop the idea or change its approach. Then return to what you were doing.
