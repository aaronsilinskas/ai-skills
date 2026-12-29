import argparse
from shelf import store


def main(argv=None):
    parser = argparse.ArgumentParser(prog="shelf")
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("list")
    a.add_argument("title")
    s = sub.add_parser("show")
    s.add_argument("list")
    args = parser.parse_args(argv)
    if args.cmd == "add":
        return store.add(args.list, args.title)
    return store.show(args.list)
