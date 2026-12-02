import csv
import json
from pathlib import Path
from xml.etree import ElementTree


def run(out, fmt="json"):
    index = [{"path": str(p), "size": p.stat().st_size} for p in Path(".").rglob("*") if p.is_file()]
    WRITERS[fmt](index, Path(out))
    return 0


def _json(index, out):
    out.write_text(json.dumps(index, indent=2))


def _csv(index, out):
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["path", "size"])
        writer.writeheader()
        writer.writerows(index)


def _xml(index, out):
    root = ElementTree.Element("index")
    for entry in index:
        ElementTree.SubElement(root, "file", path=entry["path"], size=str(entry["size"]))
    ElementTree.ElementTree(root).write(out)


WRITERS = {"json": _json, "csv": _csv, "xml": _xml}
