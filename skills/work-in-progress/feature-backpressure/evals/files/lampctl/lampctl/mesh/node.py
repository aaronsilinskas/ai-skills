from lampctl.mesh import packet as packets
from lampctl.mesh.queue import RetryQueue, SeenPackets
from lampctl.mesh.routing import RoutingTable

BROADCAST = 0xFFFF
MAX_HOPS = 6


class Node:
    def __init__(self, address):
        self.address = address
        self.outbox = []
        self.inbox = []
        self._sequence = 0
        self._routes = RoutingTable(address)
        self._retries = RetryQueue()
        self._seen = SeenPackets()

    def send(self, target, payload, now):
        next_hop = self._routes.next_hop(target, now)
        if next_hop is None:
            return False
        packet = self._packet(packets.DATA, target, payload)
        self._retries.add(packet, next_hop, now)
        self.outbox.append((next_hop, packet.encode()))
        return True

    def announce(self, now):
        packet = self._packet(packets.BEACON, BROADCAST, self._routes.beacon(now))
        self.outbox.append((BROADCAST, packet.encode()))

    def receive(self, neighbour, data, now):
        try:
            packet = packets.decode(data)
        except packets.PacketError:
            return
        if packet.kind == packets.BEACON:
            self._routes.merge_beacon(neighbour, packet.payload, now)
            return
        if packet.target != self.address:
            self._forward(packet, now)
            return
        if packet.kind == packets.ACK:
            self._retries.acknowledge(int.from_bytes(packet.payload, "big"))
            return
        self._acknowledge(packet, neighbour)
        if self._seen.is_new(packet.source, packet.sequence):
            self.inbox.append((packet.source, packet.payload))

    def tick(self, now):
        ready, failed = self._retries.due(now)
        for pending in ready:
            self.outbox.append((pending.next_hop, pending.packet.encode()))
        for pending in failed:
            self._routes.forget(pending.next_hop)

    def _forward(self, packet, now):
        if packet.hops <= 1:
            return
        next_hop = self._routes.next_hop(packet.target, now)
        if next_hop is not None:
            self.outbox.append((next_hop, packet.forwarded().encode()))

    def _acknowledge(self, packet, neighbour):
        reply = self._packet(packets.ACK, packet.source, packet.sequence.to_bytes(2, "big"))
        self.outbox.append((neighbour, reply.encode()))

    def _packet(self, kind, target, payload):
        self._sequence = (self._sequence + 1) & 0xFFFF
        return packets.Packet(kind, self.address, target, self._sequence, MAX_HOPS, payload)
