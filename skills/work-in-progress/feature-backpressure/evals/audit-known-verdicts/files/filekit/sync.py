import filecmp
import shutil
from pathlib import Path

MARKER = ".filekit"


def run(src, dest, verbose=False, force=False, checksum=False, settings=None):
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()) and not (dest / MARKER).exists() and not force:
        print("destination holds files filekit didn't write; pass --force to sync anyway")
        return 2
    dest.mkdir(parents=True, exist_ok=True)
    (dest / MARKER).touch()
    copied = 0
    for path in Path(src).rglob("*"):
        if not path.is_file():
            continue
        target = dest / path.relative_to(src)
        if target.exists():
            if checksum and filecmp.cmp(path, target, shallow=False):
                continue
            if not checksum and target.stat().st_mtime >= path.stat().st_mtime:
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
        if verbose:
            print(_paint(str(target), settings))
    print(f"copied {copied} files")
    return 0


def _paint(text, settings):
    if settings and settings.get("color") == "always":
        return f"\033[32m{text}\033[0m"
    return text
