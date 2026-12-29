from lampctl import protocol

HELP = "Set the lamp's colour."


def arguments(parser):
    for channel in ("red", "green", "blue"):
        parser.add_argument(channel, type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.COLOR, a.red, a.green, a.blue))
