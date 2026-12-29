import json
from pathlib import Path

PATH = Path("shelf.json")


def load():
    return json.loads(PATH.read_text()) if PATH.exists() else {}


def add(name, title):
    lists = load()
    lists.setdefault(name, []).append(title)
    PATH.write_text(json.dumps(lists, indent=2))
    return 0


def show(name):
    for title in load().get(name, []):
        print(title)
    return 0
