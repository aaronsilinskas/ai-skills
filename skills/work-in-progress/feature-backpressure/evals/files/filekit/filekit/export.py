import json
from pathlib import Path


def run(out):
    index = [{"path": str(p), "size": p.stat().st_size} for p in Path(".").rglob("*") if p.is_file()]
    Path(out).write_text(json.dumps(index, indent=2))
    return 0
