import argparse
import hashlib
import tomllib
from pathlib import Path

from filekit import export, sync, upload


def main(argv=None):
    parser = argparse.ArgumentParser(prog="filekit")
    sub = parser.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sync")
    s.add_argument("src")
    s.add_argument("dest")
    s.add_argument("--verbose", "-v", action="store_true")
    s.add_argument("--force", action="store_true")
    s.add_argument("--checksum", action="store_true")

    e = sub.add_parser("export")
    e.add_argument("--out", required=True)
    e.add_argument("--format", choices=["json", "csv", "xml"], default="json")

    u = sub.add_parser("upload")
    u.add_argument("archive")
    u.add_argument("--retries", type=int, default=3)

    h = sub.add_parser("hash")
    h.add_argument("file")

    args = parser.parse_args(argv)
    if args.cmd == "sync":
        return sync.run(args.src, args.dest, args.verbose, args.force, args.checksum, load_config())
    if args.cmd == "export":
        return export.run(args.out, args.format)
    if args.cmd == "upload":
        return upload.run(args.archive, args.retries)
    print(f"{hashlib.sha256(Path(args.file).read_bytes()).hexdigest()}  {args.file}")
    return 0


def load_config(path="filekit.toml"):
    settings = {"color": "always"}
    if Path(path).exists():
        settings.update(tomllib.loads(Path(path).read_text()))
    return settings
