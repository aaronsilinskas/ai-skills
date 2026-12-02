import hashlib
from pathlib import Path


def run(file):
    digest = hashlib.sha256(Path(file).read_bytes()).hexdigest()
    print(f"{digest}  {file}")
    return 0
