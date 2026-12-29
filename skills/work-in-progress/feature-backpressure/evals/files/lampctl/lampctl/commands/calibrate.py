from lampctl import protocol

HELP = "Correct the lamp's white point, one gain per channel."


def arguments(parser):
    parser.add_argument("red", type=int)
    parser.add_argument("green", type=int)
    parser.add_argument("blue", type=int)


def run(a, transport):
    transport.request(protocol.frame(protocol.CALIBRATE, a.red, a.green, a.blue))
    print("white point corrected")
