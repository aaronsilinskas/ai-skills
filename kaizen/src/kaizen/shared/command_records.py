"""The command record: each command module sets one as its parser's ``command`` default, and
``shared/cli.py`` calls its handler.

A handler that returns ``None`` has succeeded, and one that returns an int exits with it; it fails
by raising, which the CLI reports.
"""

from argparse import Namespace
from collections.abc import Callable
from dataclasses import dataclass

from kaizen.shared.common import Runner
from kaizen.shared.home import Home


@dataclass(frozen=True)
class HomeCommand:
    """A command: run in the home found for it, after the synced version check."""

    handler: Callable[[Namespace, Runner, Home], int | None]
