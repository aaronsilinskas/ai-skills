import random

HOP_SECONDS = 1.5
PLAYER_COLORS = [(200, 255, 0), (0, 200, 255)]


class Fireflies:
    def __init__(self, ring):
        self._ring = ring
        self._mode = "solo"
        self._flies = [0]
        self._hop_at = 0

    def next_mode(self):
        self._mode = "duel" if self._mode == "solo" else "solo"
        self._flies = [0] if self._mode == "solo" else [0, len(self._ring) // 2]

    def on_shake(self, now):
        self._scatter(now)

    def draw(self, now):
        if now >= self._hop_at:
            self._scatter(now)
        self._ring.fill((0, 0, 0))
        for player, position in enumerate(self._flies):
            self._ring[position] = PLAYER_COLORS[player]

    def _scatter(self, now):
        self._flies = [random.randrange(len(self._ring)) for _ in self._flies]
        self._hop_at = now + HOP_SECONDS
