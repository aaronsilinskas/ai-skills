from lampctl import protocol

HELP = "Flash the lamp at a set time, once."


def arguments(parser):
    parser.add_argument("hour", type=int)
    parser.add_argument("minute", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.ALARM, a.hour, a.minute))
    print(f"alarm set for {a.hour:02d}:{a.minute:02d}")
