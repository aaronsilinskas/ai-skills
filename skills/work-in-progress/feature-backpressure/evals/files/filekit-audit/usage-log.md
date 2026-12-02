# filekit usage log, 2026-09-01 to 2026-11-30

Every run and refusal across the 52 sessions of the window, rolled up by command line.
Each session also records the files it edited and the skills it ran.
`upload --retries` shipped in 0.4.0 on 2026-11-28.

## Runs

| Command line | Runs | Sessions |
| --- | --- | --- |
| `filekit sync SRC DEST` | 22 | many |
| `filekit sync SRC DEST --verbose` | 12 | many |
| `filekit sync SRC DEST -v` | 6 | many |
| `filekit sync SRC DEST --force` | 4 | s-005, s-012, s-026, s-033, each right after a refusal |
| `filekit sync SRC DEST --verbose --force` | 1 | s-019, right after a refusal |
| `filekit sync a b --checksum` | 1 | s-052 |
| `filekit export --out FILE` | 18 | many |
| `filekit export --out FILE --format csv` | 12 | many |
| `filekit export --out x.xml --format xml` | 1 | s-052 |
| `filekit upload ARCHIVE` | 20 | many |
| `filekit upload test.tar --retries 5` | 3 | s-046 |
| `filekit upload a.tar --retries 2` | 1 | s-052 |
| `filekit hash FILE` | 9 | many |
| `filekit hash a.tar` | 1 | s-052 |

## Refusals

`destination holds files filekit didn't write; pass --force to sync anyway` fired 6 times: s-005, s-012, s-019, s-026, s-033 and s-038.

## Sessions that edited code or ran skills

| Session | Date | Edited | Skills |
| --- | --- | --- | --- |
| s-046 | 2026-11-27 | filekit/upload.py, filekit/cli.py | - |
| s-052 | 2026-11-30 | - | feature-backpressure |

## Installs

12 installs report their `filekit.toml`. All 12 set `color = "never"`.

## Open issues

#11 (2026-11-02), sync refuses my backup drive after I restored it on a new laptop: "I copied my backup drive over from my old machine and now `filekit sync` says the destination holds files filekit didn't write. Everything in there was written by filekit. I have to pass `--force` every time."
