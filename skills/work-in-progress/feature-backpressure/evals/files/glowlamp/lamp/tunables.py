import tomllib
from pathlib import Path

SCENES = Path(__file__).parent / "scenes"


def load(scene):
    return tomllib.loads((SCENES / f"{scene}.toml").read_text())
