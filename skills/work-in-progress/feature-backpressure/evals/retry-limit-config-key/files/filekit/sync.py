import shutil
from pathlib import Path


def run(src, dest):
    copied = 0
    for path in Path(src).rglob("*"):
        if path.is_file():
            target = Path(dest) / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1
    print(f"copied {copied} files")
    return 0
