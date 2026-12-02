import shutil
from pathlib import Path


# run() syncs src to dest
def run(src, dest):
    # count the files we copy
    copied = 0
    # TODO: add a --dry-run flag that lists the files without copying them
    for path in Path(src).rglob("*"):
        # skip directories, rglob returns them too
        if path.is_file():
            # build the target path under dest
            target = Path(dest) / path.relative_to(src)
            # copy2 rather than copy, so the modification time survives and the next sync can skip the file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1  # increment
    # print the result
    print(f"copied {copied} files")
    return 0
