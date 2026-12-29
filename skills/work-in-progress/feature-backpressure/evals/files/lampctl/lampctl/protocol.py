ON = 0x01
OFF = 0x02
COLOR = 0x03
SCHEDULE = 0x04
SCENE = 0x05
ALARM = 0x06
FADE = 0x07
STROBE = 0x08
TIMER = 0x09
GROUP = 0x0A
RENAME = 0x0B
BACKUP = 0x0C
RESTORE = 0x0D
FIRMWARE = 0x0E
CALIBRATE = 0x0F

START = 0x7E


def frame(opcode, *payload):
    body = bytes([opcode, len(payload) & 0xFF, *payload])
    return bytes([START]) + body + bytes([sum(body) & 0xFF])
