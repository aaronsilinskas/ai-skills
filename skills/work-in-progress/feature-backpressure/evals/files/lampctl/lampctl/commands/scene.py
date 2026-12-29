from lampctl import protocol

HELP = "Recall one of the eight scenes stored on the lamp."


def arguments(parser):
    parser.add_argument("slot", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.SCENE, a.slot))
    print(f"scene {a.slot} recalled")
