from lampctl import protocol

HELP = "Change the name the lamp shows on the network."


def arguments(parser):
    parser.add_argument("name")


def run(a, transport):
    transport.request(protocol.frame(protocol.RENAME, *a.name.encode()))
    print(f"renamed to {a.name}")
