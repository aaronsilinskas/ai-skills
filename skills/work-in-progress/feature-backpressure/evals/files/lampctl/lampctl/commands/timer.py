from lampctl import protocol

HELP = "Turn the lamp off after up to 255 minutes."


def arguments(parser):
    parser.add_argument("minutes", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.TIMER, a.minutes))
    print(f"off in {a.minutes} minutes")
