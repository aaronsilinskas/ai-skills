# Changelog

## 0.4.0 (2026-11-28)

- `upload --retries N` sets how many times an upload is retried.

## 0.3.0 (2026-07-15)

- `export --format` chooses the output: `json` (the default), `csv` or `xml`.
- `sync --checksum` compares files by content instead of by modification time.
- `color` key in `filekit.toml`.

## 0.2.0 (2026-05-10)

- `sync --verbose` prints every file it copies; `-v` is its short form.
- `sync --force` syncs into a destination that holds files filekit didn't write.
- `hash FILE` prints a file's SHA-256 digest.

## 0.1.0 (2026-03-01)

- `sync`, `export` (JSON) and `upload`.
