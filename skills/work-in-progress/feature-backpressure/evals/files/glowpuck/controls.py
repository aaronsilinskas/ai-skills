SHORT_PRESS = "short"
LONG_PRESS = "long"
SHAKE = "shake"

LONG_PRESS_SECONDS = 0.8
SHAKE_THRESHOLD = 18


class Controls:
    def __init__(self, button, motion):
        self._button = button
        self._motion = motion
        self._pressed_at = None

    def poll(self, now):
        pressed = not self._button.value
        if pressed and self._pressed_at is None:
            self._pressed_at = now
        elif not pressed and self._pressed_at is not None:
            held = now - self._pressed_at
            self._pressed_at = None
            return LONG_PRESS if held >= LONG_PRESS_SECONDS else SHORT_PRESS
        if self._motion.shake(shake_threshold=SHAKE_THRESHOLD):
            return SHAKE
        return None
