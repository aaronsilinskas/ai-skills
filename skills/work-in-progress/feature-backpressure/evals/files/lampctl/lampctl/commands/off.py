from lampctl import protocol

HELP = "Turn the lamp off."


def arguments(parser):
    pass


def run(a, transport):
    transport.request(protocol.frame(protocol.OFF))
