# lampctl

A CLI that controls desk and hall lamps over USB serial or Wi-Fi.

    lampctl desk on
    lampctl hall color 255 120 0
    lampctl desk timer 30

`lamps.toml` names each lamp, with a `port` or a `host`, and its `driver`.
[docs/commands.md](docs/commands.md) lists every command.
`usage-log.md` holds the runs that were counted.
