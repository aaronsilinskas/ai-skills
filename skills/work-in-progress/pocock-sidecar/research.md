# research: sidecar notes

Refinements to the `research` skill, and to any audit whose findings become issues.
Put these rules in the research agent's brief, since it starts with a fresh context window.

## Audits

A read-only audit, and any repo evidence cited in an issue, reads the default branch on `origin`, not the main checkout's working tree.
The main checkout may hold uncommitted drafts and lag `origin`, so reading it cites stale code or plans work that has already merged.
Fetch first, then read with `git -C <repo> show origin/<default>:<path>` and `git -C <repo> grep <pattern> origin/<default>`, or in a fresh worktree from `origin/<default>`.

## Negative claims

A negative claim says something doesn't exist: "no caller", "unused", "nothing registers it".
One search that misses a spelling or a path proves nothing, yet the claim reads as settled once it reaches an issue, and a wrong "unused" deletes live code.

- **Search every spelling, repo-wide.** Search the whole repo, not one folder, for every way the thing can be named or called (`self.on(`, `Base.on(self`, `super().on(`), and write the exact command beside the claim, so a reader can rerun it.
- **Test a claim that backs a change.** When the claim backs a behaviour change, such as a deletion, apply the change in a scratch worktree, run the test suite, and report the result with the claim.
- **Carry hedges into issues.** When a finding goes into an issue, its evidence and hedges go with it: a "first check X" becomes an acceptance check the implementer runs, never a stated fact.

## Sources

- **Report a site that refuses fetching.** When a site refuses automated fetches (an HTTP 403 to every fetch tool), name it and the pages wanted in the findings, for a browser pass by the main session. A workaround (another user agent, a mirror, a secondary write-up) either trips the session's permission checks or swaps the primary source for a weaker one.
- **Store sources beside the notes.** Save each fetched primary source (a PDF, a page) next to the notes that cite it, so a reader can check a claim without fetching it again.

## Output

- **Notes file first, handback as fallback.** A research agent writes its notes file as Matt's `research` skill says. Only when the harness refuses that write does it return the findings in its handback text, and the main session saves the file.

## Several homes on one machine

- **Transcripts.** When one machine holds several homes, research and audit agents read only the Claude Code transcript folders (the `projects/` folder of its config directory) that belong to the current home and its projects. Each folder's name encodes a project's path, so match the names against the home's project list. Reading the rest pulls another home's work into this one.
