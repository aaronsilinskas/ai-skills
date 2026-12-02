import argparse
from filekit import sync, export, upload


def main(argv=None):
    parser = argparse.ArgumentParser(prog="filekit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync")
    s.add_argument("src")
    s.add_argument("dest")
    e = sub.add_parser("export")
    e.add_argument("--out", required=True)
    u = sub.add_parser("upload")
    u.add_argument("archive")
    args = parser.parse_args(argv)
    if args.cmd == "sync":
        return sync.run(args.src, args.dest)
    if args.cmd == "export":
        return export.run(args.out)
    return upload.run(args.archive)
