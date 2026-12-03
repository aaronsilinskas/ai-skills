# code-review: sidecar notes

Refinements to the `code-review` skill. Where a note here differs from the skill, follow the note.

## Docs agree with the change

Paste this check into the Standards sub-agent's brief beside the smell baseline, as a judgement call that applies whether or not the repo documents it:

> **Docs agree with the change.** When the diff changes behaviour, search the whole repo for the changed names and the behaviour's key words, and flag every sentence the diff makes false: in READMEs, agent docs, docstrings, the glossary and domain docs, including lines the diff never touched. Quote each sentence with its file and line.

A diff shows only the lines it changed, so a sentence elsewhere that the change made false passes a review that reads only the diff.
