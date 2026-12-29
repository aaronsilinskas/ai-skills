from collections import OrderedDict
from dataclasses import dataclass

RETRY_SECONDS = 0.4
MAX_ATTEMPTS = 5
REMEMBERED = 256


@dataclass
class Pending:
    packet: object
    next_hop: int
    attempts: int
    due_at: float


class RetryQueue:
    def __init__(self):
        self._pending = {}

    def add(self, packet, next_hop, now):
        self._pending[packet.sequence] = Pending(packet, next_hop, 1, now + RETRY_SECONDS)

    def acknowledge(self, sequence):
        return self._pending.pop(sequence, None) is not None

    def due(self, now):
        ready, failed = [], []
        for sequence, pending in list(self._pending.items()):
            if pending.due_at > now:
                continue
            if pending.attempts >= MAX_ATTEMPTS:
                failed.append(pending)
                del self._pending[sequence]
                continue
            pending.attempts += 1
            pending.due_at = now + RETRY_SECONDS * 2 ** (pending.attempts - 1)
            ready.append(pending)
        return ready, failed


class SeenPackets:
    def __init__(self):
        self._seen = OrderedDict()

    def is_new(self, source, sequence):
        key = (source, sequence)
        if key in self._seen:
            self._seen.move_to_end(key)
            return False
        self._seen[key] = True
        if len(self._seen) > REMEMBERED:
            self._seen.popitem(last=False)
        return True
