# research: sidecar notes

Refinements to the `research` skill, and to any audit whose findings become issues. Where a note here differs from the skill, follow the note.
Put these rules in the research agent's brief, since it starts with a fresh context window.

## Negative claims

A negative claim says something doesn't exist: "no caller", "unused", "nothing registers it".
One search that misses a spelling or a path proves nothing, yet the claim reads as settled once it reaches an issue, and a wrong "unused" deletes live code.

- **Search every spelling, repo-wide.** Search the whole repo, not one folder, for every way the thing can be named or called (`self.on(`, `Base.on(self`, `super().on(`), and write the exact command beside the claim, so a reader can rerun it.
- **Test a claim that backs a change.** When the claim backs a behaviour change, such as a deletion, apply the change in a scratch worktree, run the test suite, and report the result with the claim.
- **Carry hedges into issues.** When a finding goes into an issue, its evidence and hedges go with it: a "first check X" becomes an acceptance check the implementer runs, never a stated fact.

## Sources

- **Report a site that refuses fetching.** When a site refuses automated fetches (an HTTP 403 to every fetch tool), name it and the pages wanted in the findings, for a browser pass by the main session. A workaround (another user agent, a mirror, a secondary write-up) either trips the session's permission checks or swaps the primary source for a weaker one.
- **Store sources beside the notes.** Save each fetched primary source (a PDF, a page) next to the notes that cite it, so a reader can check a claim without fetching it again.
- **Findings in the handback, when the write is refused.** If the harness refuses the research agent's write of its notes file, the agent returns the findings as text and the main session saves the file.
