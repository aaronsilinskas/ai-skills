import tomllib
from pathlib import Path

DEFAULTS = {"color": "always"}


def load(path="filekit.toml"):
    settings = dict(DEFAULTS)
    if Path(path).exists():
        settings.update(tomllib.loads(Path(path).read_text()))
    return settings
