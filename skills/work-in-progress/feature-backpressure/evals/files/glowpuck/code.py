import time

import board
import digitalio
import neopixel
from adafruit_lis3dh import LIS3DH_I2C

from controls import LONG_PRESS, SHAKE, SHORT_PRESS, Controls
from scenes.dice import Dice
from scenes.fireflies import Fireflies
from scenes.lantern import Lantern
from scenes.timer import Timer

ring = neopixel.NeoPixel(board.D5, 24, brightness=0.3, auto_write=False)
button = digitalio.DigitalInOut(board.D6)
button.switch_to_input(pull=digitalio.Pull.UP)
controls = Controls(button, LIS3DH_I2C(board.I2C()))

scenes = [Dice(ring), Lantern(ring), Timer(ring), Fireflies(ring)]
current = 0

while True:
    now = time.monotonic()
    event = controls.poll(now)
    if event == LONG_PRESS:
        current = (current + 1) % len(scenes)
    elif event == SHORT_PRESS:
        scenes[current].next_mode()
    elif event == SHAKE:
        scenes[current].on_shake(now)
    scenes[current].draw(now)
    ring.show()
