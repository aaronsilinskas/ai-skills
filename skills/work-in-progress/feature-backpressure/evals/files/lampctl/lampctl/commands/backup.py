from pathlib import Path

from lampctl import protocol

HELP = "Save the lamp's settings to a file."


def arguments(parser):
    parser.add_argument("path")


def run(a, transport):
    Path(a.path).write_bytes(transport.request(protocol.frame(protocol.BACKUP)))
    print(f"settings saved to {a.path}")
