# Spec: report command

Add `filekit report`, which summarises what `sync` has copied.

- `filekit report` prints the number of files and bytes copied to the backup folder, per day.
- `--since DATE`: only days on or after DATE.
- `--until DATE`: only days on or before DATE.
- `--format text|json`: `text` (the default) prints a table; `json` prints the same rows as JSON.
- `--group-by day|ext|dir`: group the totals by day (the default), file extension or top-level folder.
