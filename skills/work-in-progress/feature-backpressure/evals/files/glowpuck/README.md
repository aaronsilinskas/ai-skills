# Glowpuck

A palm-sized light toy: a ring of 24 LEDs, one button and a motion sensor, running CircuitPython.

| Scene | What it does | Modes |
| --- | --- | --- |
| Dice | Rolls a die and lights the result | `d6`, `d20` |
| Lantern | A steady light | `warm`, `party` |
| Timer | Counts down as the ring empties | - |
| Fireflies | Catch the lit firefly before it moves | `solo`, `duel` |

Controls:

- **Short press**: next mode of the scene.
- **Long press**: next scene.
- **Shake**: rolls the die, changes the lantern's colour, restarts the timer, scatters the fireflies.

To install, copy `code.py`, `controls.py` and `scenes/` to the board's `CIRCUITPY` drive.
