import math

from lamp import tunables


def frame(t):
    """Brightness (0 to 1) and colour temperature at `t` seconds."""
    tune = tunables.load("candle")
    flicker = math.sin(2 * math.pi * tune["flicker_hz"] * t)
    drift = math.sin(2 * math.pi * t / tune["drift_s"])
    level = 1 - tune["flicker_depth"] * (0.5 + 0.25 * flicker + 0.25 * drift)
    return level, tune["warmth_k"]
