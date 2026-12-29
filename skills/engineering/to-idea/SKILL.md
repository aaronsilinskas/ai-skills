---
name: to-idea
description: Park a discovery or new idea as a short issue to revisit later, without derailing the current task. A quick stub, not a fleshed-out spec.
argument-hint: "the idea to capture (or leave blank to pull it from the conversation)"
disable-model-invocation: true
---

# To Idea

Capture a discovery or new idea as a **stub, not a spec**. Write it from what you already know, with no investigation, so the current task keeps moving.

The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-skills`.

## Process

1. **Draft a short issue.** The body is 2 to 4 sentences: what the idea is, what triggered it, why it matters, and the one question to settle first. Link the issues, PRs or discussions already in the conversation instead of restating them. Describe things by concept rather than by file path or code snippet, which go stale.

2. **Publish it** to the project issue tracker, using the issue tracker docs you were given, with exactly one label: the one the vocabulary gives the `idea` role, or `idea` if it gives none.

3. **Report** the issue URL, and tell the user to run `/grill-with-docs` when they revisit it: the project may have changed enough by then to drop the idea or change its approach. Then return to what you were doing.
