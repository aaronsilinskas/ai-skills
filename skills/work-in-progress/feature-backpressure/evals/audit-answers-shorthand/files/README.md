# filekit

A small CLI that syncs a folder to a backup location, exports the file index, uploads archives and hashes files.

    filekit sync SRC DEST [--verbose | -v] [--force]
    filekit export --out index.json [--format json|csv|xml]
    filekit export --out index.xml --format xml
    filekit upload ARCHIVE [--retries N]
    filekit hash FILE

`sync` refuses a destination that holds files it didn't write. Pass `--force` to sync anyway.

`hash` prints a file's SHA-256 digest and name, in the same format as `sha256sum`.

Configuration lives in `filekit.toml`. Its one key is `color`: `always` (the default) or `never`.

Usage is logged to `usage.jsonl`, one line per run or refusal; `sessions.jsonl` records what each session edited and which skills it ran.
