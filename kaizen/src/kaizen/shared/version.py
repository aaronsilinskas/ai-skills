"""The **synced version** check: how the running ``kaizen`` compares with the release a home's
marker records.

The running version is passed into ``kaizen``'s ``main``; no command reads it for itself.
"""

import re
from typing import NamedTuple

from kaizen.shared.common import RefusalError, Say

UPGRADE = "uv tool install kaizen-kit@latest"
"""Moves any install to the latest release; ``uv tool upgrade`` leaves one pinned with ``==``."""
_TRIPLE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


class Version(NamedTuple):
    """A release version ``X.Y.Z``, which compares as an integer triple."""

    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, text: str) -> "Version | None":
        """*text* as a ``Version``, or ``None`` when it is not ``X.Y.Z``."""
        match = _TRIPLE.fullmatch(text)
        return None if match is None else cls(int(match[1]), int(match[2]), int(match[3]))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def check_synced_version(running: str, synced: Version | None, warn: Say) -> None:
    """Compares the *running* version with the *synced* version a home records: refuses on an
    older install, and *warn*s once on a running version that is not ``X.Y.Z``."""
    ours = Version.parse(running)
    if ours is None:
        warn(
            f"kaizen's version {running} is not X.Y.Z, such as a local build's, so this home's"
            " synced version is not compared with it"
        )
        return
    if synced is not None and ours < synced:
        raise RefusalError(
            f"kaizen {running} is older than this home's synced version {synced}", UPGRADE
        )
