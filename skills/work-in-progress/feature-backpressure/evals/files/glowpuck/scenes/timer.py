DURATION_SECONDS = 120


class Timer:
    def __init__(self, ring):
        self._ring = ring
        self._started_at = None

    def next_mode(self):
        pass

    def on_shake(self, now):
        self._started_at = now

    def draw(self, now):
        if self._started_at is None:
            self._started_at = now
        left = max(0, DURATION_SECONDS - (now - self._started_at))
        lit = round(len(self._ring) * left / DURATION_SECONDS)
        for i in range(len(self._ring)):
            self._ring[i] = (0, 200, 60) if i < lit else (0, 0, 0)
        if left == 0:
            self._ring.fill((255, 0, 0) if int(now * 2) % 2 else (0, 0, 0))
