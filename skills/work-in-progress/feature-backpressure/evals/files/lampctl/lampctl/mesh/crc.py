POLYNOMIAL = 0x1021


def _table():
    table = []
    for byte in range(256):
        value = byte << 8
        for _ in range(8):
            if value & 0x8000:
                value = (value << 1) ^ POLYNOMIAL
            else:
                value <<= 1
        table.append(value & 0xFFFF)
    return table


TABLE = _table()


def crc16(data, value=0xFFFF):
    for byte in data:
        value = ((value << 8) & 0xFFFF) ^ TABLE[(value >> 8) ^ byte]
    return value
