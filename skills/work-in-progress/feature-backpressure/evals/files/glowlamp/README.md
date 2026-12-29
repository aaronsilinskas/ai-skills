# glowlamp

The software of a bedside lamp that plays light scenes.
The lamp's button runs `lamp play` with the next scene.

    lamp play candle|storm
    lamp preview candle|storm

`lamp preview` prints a scene's first three seconds in the terminal, with no lamp attached.

## Scenes

- `candle`: a candle flame, to read by.
- `storm`: a dim sky with lightning, to fall asleep to.

Each scene's tunables are in the TOML file beside its code (such as `lamp/scenes/candle.toml`).
