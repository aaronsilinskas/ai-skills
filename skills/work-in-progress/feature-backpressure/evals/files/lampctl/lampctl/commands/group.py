from lampctl import protocol

HELP = "Put the lamp in a group that switches together."


def arguments(parser):
    parser.add_argument("number", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.GROUP, a.number))
    print(f"joined group {a.number}")
