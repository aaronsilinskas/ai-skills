import random

COLORS = {"d6": (255, 255, 255), "d20": (0, 120, 255)}
SIDES = {"d6": 6, "d20": 20}


class Dice:
    def __init__(self, ring):
        self._ring = ring
        self._mode = "d6"
        self._result = 1

    def next_mode(self):
        self._mode = "d20" if self._mode == "d6" else "d6"
        self._result = 1

    def on_shake(self, now):
        self._result = random.randint(1, SIDES[self._mode])

    def draw(self, now):
        self._ring.fill((0, 0, 0))
        for i in range(self._result):
            self._ring[i] = COLORS[self._mode]
