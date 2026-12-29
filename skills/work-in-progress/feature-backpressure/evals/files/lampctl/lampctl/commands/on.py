from lampctl import protocol

HELP = "Turn the lamp on."


def arguments(parser):
    pass


def run(a, transport):
    transport.request(protocol.frame(protocol.ON))
