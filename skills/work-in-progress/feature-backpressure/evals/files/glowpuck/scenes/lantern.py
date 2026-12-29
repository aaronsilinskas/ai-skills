import random

from rainbowio import colorwheel

WARM_COLORS = [(255, 140, 40), (255, 90, 10), (255, 180, 90)]


class Lantern:
    def __init__(self, ring):
        self._ring = ring
        self._mode = "warm"
        self._color = 0
        self._offset = 0

    def next_mode(self):
        self._mode = "party" if self._mode == "warm" else "warm"

    def on_shake(self, now):
        self._color = (self._color + 1) % len(WARM_COLORS)
        self._offset = random.randint(0, 255)

    def draw(self, now):
        if self._mode == "warm":
            self._ring.fill(WARM_COLORS[self._color])
            return
        spin = int(now * 80) + self._offset
        for i in range(len(self._ring)):
            self._ring[i] = colorwheel((spin + i * 10) & 255)
