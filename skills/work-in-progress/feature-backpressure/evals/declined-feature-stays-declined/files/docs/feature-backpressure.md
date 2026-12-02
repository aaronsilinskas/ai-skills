# Feature backpressure ledger

| Feature | Verdict | Value | Reason | Date | Revisit when |
| --- | --- | --- | --- | --- | --- |
| `sync --watch` | decline | low | one request, and a cron job running `filekit sync` covers it | 2026-10-14 | a second user asks for it |
| `export --format csv` | deferred | unsure | every request names JSON | 2026-10-14 | an issue asks for CSV |
