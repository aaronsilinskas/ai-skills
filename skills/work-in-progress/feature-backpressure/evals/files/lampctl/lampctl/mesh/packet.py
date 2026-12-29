import struct
from dataclasses import dataclass, replace

from lampctl.mesh.crc import crc16

HEADER = struct.Struct(">BBHHHBB")
VERSION = 1
MAX_PAYLOAD = 180

DATA = 0
ACK = 1
BEACON = 2


class PacketError(ValueError):
    pass


@dataclass(frozen=True)
class Packet:
    kind: int
    source: int
    target: int
    sequence: int
    hops: int
    payload: bytes = b""

    def encode(self):
        if len(self.payload) > MAX_PAYLOAD:
            raise PacketError(f"payload of {len(self.payload)} bytes is over {MAX_PAYLOAD}")
        header = HEADER.pack(
            VERSION, self.kind, self.source, self.target, self.sequence, self.hops, len(self.payload)
        )
        body = header + self.payload
        return body + crc16(body).to_bytes(2, "big")

    def forwarded(self):
        return replace(self, hops=self.hops - 1)


def decode(data):
    if len(data) < HEADER.size + 2:
        raise PacketError("packet is shorter than its header")
    body, checksum = data[:-2], int.from_bytes(data[-2:], "big")
    if crc16(body) != checksum:
        raise PacketError("checksum does not match")
    version, kind, source, target, sequence, hops, length = HEADER.unpack(body[: HEADER.size])
    if version != VERSION:
        raise PacketError(f"unknown version {version}")
    payload = body[HEADER.size :]
    if len(payload) != length:
        raise PacketError("payload length does not match its header")
    return Packet(kind, source, target, sequence, hops, payload)
