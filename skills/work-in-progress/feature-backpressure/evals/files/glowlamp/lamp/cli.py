import argparse
import time

from lamp import leds, preview
from lamp.scenes import candle, storm

SCENES = {"candle": candle, "storm": storm}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lamp")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("play")
    p.add_argument("scene", choices=SCENES)

    v = sub.add_parser("preview")
    v.add_argument("scene", choices=SCENES)

    args = parser.parse_args(argv)
    if args.cmd == "preview":
        return preview.run(SCENES[args.scene])
    start = time.monotonic()
    while True:
        leds.show(*SCENES[args.scene].frame(time.monotonic() - start))
