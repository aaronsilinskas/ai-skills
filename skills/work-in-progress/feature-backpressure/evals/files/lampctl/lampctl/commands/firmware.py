from pathlib import Path

from lampctl import protocol

HELP = "Send a firmware image to the lamp."


def arguments(parser):
    parser.add_argument("path")


def run(a, transport):
    image = Path(a.path).read_bytes()
    for start in range(0, len(image), 128):
        transport.request(protocol.frame(protocol.FIRMWARE, *image[start : start + 128]))
    print(f"sent {len(image)} bytes")
