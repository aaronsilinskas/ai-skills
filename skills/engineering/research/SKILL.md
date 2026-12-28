---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
license: MIT. LICENSE.txt has complete terms
metadata:
  author: Matt Pocock
  source: https://github.com/mattpocock/skills
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it. To audit a repo, read its default branch on `origin`, not the working tree. If a site refuses automated fetches, report it and the pages you wanted rather than work around it.
2. Write the findings to a single Markdown file, citing each claim's source. Before you claim that a repo lacks or doesn't use something, search all of it for every spelling, and write the command beside the claim.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.
