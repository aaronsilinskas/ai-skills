from lampctl import protocol

HELP = "Turn the lamp on at a set time each day."


def arguments(parser):
    parser.add_argument("hour", type=int)
    parser.add_argument("minute", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.SCHEDULE, a.hour, a.minute))
    print(f"schedule set for {a.hour:02d}:{a.minute:02d}")
