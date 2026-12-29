from dataclasses import dataclass

EXPIRY_SECONDS = 90


@dataclass
class Route:
    next_hop: int
    distance: int
    seen_at: float


class RoutingTable:
    def __init__(self, address):
        self._address = address
        self._routes = {}

    def learn(self, target, next_hop, distance, now):
        if target == self._address:
            return False
        known = self._routes.get(target)
        if known and known.next_hop != next_hop and known.distance <= distance:
            if now - known.seen_at < EXPIRY_SECONDS:
                return False
        self._routes[target] = Route(next_hop, distance, now)
        return True

    def next_hop(self, target, now):
        route = self._routes.get(target)
        if route is None:
            return None
        if now - route.seen_at >= EXPIRY_SECONDS:
            del self._routes[target]
            return None
        return route.next_hop

    def forget(self, next_hop):
        lost = [target for target, route in self._routes.items() if route.next_hop == next_hop]
        for target in lost:
            del self._routes[target]
        return lost

    def beacon(self, now):
        entries = [(self._address, 0)]
        for target, route in sorted(self._routes.items()):
            if now - route.seen_at < EXPIRY_SECONDS:
                entries.append((target, route.distance))
        return b"".join(target.to_bytes(2, "big") + bytes([distance]) for target, distance in entries)

    def merge_beacon(self, neighbour, payload, now):
        changed = False
        for start in range(0, len(payload) - 2, 3):
            target = int.from_bytes(payload[start : start + 2], "big")
            distance = payload[start + 2] + 1
            changed |= self.learn(target, neighbour, distance, now)
        return changed
