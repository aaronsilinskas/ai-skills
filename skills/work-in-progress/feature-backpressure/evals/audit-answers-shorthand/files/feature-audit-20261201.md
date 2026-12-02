| Feature | Parent | Use case | Verdict | Confidence | Evidence |
| --- | --- | --- | --- | --- | --- |
| `sync` | - | A user copies a folder to their backup drive. | keep | - | 45 runs in 40 of 52 sessions, usage log |
| `sync --verbose` | `sync` | A user sees each file a sync copies. | keep | - | 12 of 45 sync runs |
| `sync -v` | `sync --verbose` | The short spelling of `--verbose`. | trivial | - | 6 of 45 sync runs |
| `sync --force` | `sync` | A user syncs into a destination filekit didn't write. | keep | - | 5 runs after 6 refusals; design change: recognise a destination filekit wrote (#11), then drop the flag |
| `sync --checksum` | `sync` | A user compares files by content rather than by date. | cut | high | 0 of 45 runs, no caller |
| `export` | - | A user writes the file index for another tool. | keep | - | 30 runs, usage log |
| `export --format` | `export` | A user picks the index's file format. | keep | - | 12 of 30 export runs pass it |
| `export --format json` | `export --format` | The default output. | keep | - | 18 of 30 export runs |
| `export --format csv` | `export --format` | The accountant opens the index in a spreadsheet. | settled | - | ledger row, 2026-11-20 |
| `export --format xml` | `export --format` | Inferred: a user feeds the index to a tool that reads XML. | cut | medium | 0 of 30 runs; a README example passes it |
| `upload` | - | A user uploads a backup archive. | keep | - | 20 runs, usage log |
| `upload --retries` | `upload` | A user on a flaky connection retries more often. | measure | low | only build-session calls |
| `hash` | - | A user checks an archive's digest. | merge | medium | 9 runs; `sha256sum` does the same |
| `color` | `sync` | A user turns off coloured output. | cut | medium | 12 of 12 installs set `never` |
