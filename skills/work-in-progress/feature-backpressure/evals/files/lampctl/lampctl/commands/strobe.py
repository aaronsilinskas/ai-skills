from lampctl import protocol

HELP = "Flash the lamp at a fixed rate until the next command."


def arguments(parser):
    parser.add_argument("hertz", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.STROBE, a.hertz))
    print(f"strobing at {a.hertz} Hz")
