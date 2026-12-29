from lampctl import protocol

HELP = "Fade to a brightness over a number of seconds."


def arguments(parser):
    parser.add_argument("level", type=int)
    parser.add_argument("seconds", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.FADE, a.level, a.seconds))
    print(f"fading to {a.level}")
