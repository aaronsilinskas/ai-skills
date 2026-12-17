"""Load the air-quality-data API keys from ~/.config/air-quality-data/.env."""

import os
from pathlib import Path

ENV_FILE = Path.home() / ".config" / "air-quality-data" / ".env"


def load_env_file() -> None:
    """Load KEY=VALUE pairs from ENV_FILE into os.environ. Existing env vars take precedence."""
    if not ENV_FILE.exists():
        return
    with open(ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
