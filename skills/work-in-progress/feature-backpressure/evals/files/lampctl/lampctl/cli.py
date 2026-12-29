import argparse
import tomllib
from importlib import import_module
from pathlib import Path

from lampctl.commands import COMMANDS
from lampctl.transport import SerialTransport, WifiTransport


def build_parser():
    parser = argparse.ArgumentParser(prog="lampctl")
    parser.add_argument("lamp")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, module in COMMANDS.items():
        module.arguments(sub.add_parser(name, help=module.HELP))
    return parser


def connect(lamp):
    if "host" in lamp:
        link = WifiTransport(lamp["host"])
    else:
        link = SerialTransport(lamp["port"])
    driver = import_module(f"lampctl.drivers.{lamp['driver']}")
    return driver.Driver(link)


def main(argv=None):
    args = build_parser().parse_args(argv)
    lamps = tomllib.loads(Path("lamps.toml").read_text())
    COMMANDS[args.command].run(args, connect(lamps[args.lamp]))
    return 0
