from pathlib import Path

from lampctl import protocol

HELP = "Load the lamp's settings from a file."


def arguments(parser):
    parser.add_argument("path")


def run(a, transport):
    transport.request(protocol.frame(protocol.RESTORE, *Path(a.path).read_bytes()))
    print(f"settings loaded from {a.path}")
