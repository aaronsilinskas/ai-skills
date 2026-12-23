# A failing test outside the change

When a test the change didn't touch fails, settle its verdict before reporting.
Run the test alone, then its file, each on the ticket and on its base, as **Comparing against the base** in [implement.md](implement.md) says.
Report one verdict, quoting each command and its results on each side as evidence.

- **caused**: it fails every run on the ticket and passes every run on the base. Fix it in this ticket.
- **pre-existing**: it fails every run on both. Name the test in the report, so it can be filed as its own issue.
- **flaky**: any other mix of results, or the test alone and its file disagree. Name the test in the report too.
