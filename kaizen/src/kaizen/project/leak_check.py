"""``kaizen project leak-check``: run the **leak check** on a project's main checkout or ticket
worktree before a push, or on its staged files before a commit."""

import argparse
import textwrap
from pathlib import Path

from kaizen.shared.command_records import HomeCommand
from kaizen.shared.common import Runner, Say, Subparsers
from kaizen.shared.home import Home
from kaizen.shared.leak import leak_check, leak_outcome
from kaizen.shared.registry import resolve_checkout


def leak_check_project(
    run: Runner,
    path: Path | None = None,
    *,
    home: Home,
    staged: bool = False,
    say: Say = print,
) -> None:
    """Refuses, listing each offending line, when the tracked files of the checkout at *path*
    (default: the one the command runs in), a project's main checkout or ticket worktree, point
    outside the project; when *staged*, its index instead, the files the next commit records. A
    private project is never checked, and it says so."""
    project, checkout = resolve_checkout(run, path, home.registry)
    checked = leak_check(checkout, home, run, project=project, staged=staged)
    where = "staged in" if staged else "in"
    say(leak_outcome(checked, f"{where} {project.name} at {checkout}"))


def add_parser(subparsers: Subparsers) -> None:
    parser = subparsers.add_parser(
        "leak-check",
        help="run the leak check on the current project or a ticket worktree",
        description=textwrap.fill(
            "Run before any push or PR that `kaizen ticket ship` and the `kaizen spec` commands "
            "don't make (they run the check themselves): from the project's root or a ticket "
            "worktree, or pointed at one. The check runs for public projects only: in a private "
            "project it says it has nothing to check and exits 0. In a public one, search that "
            "checkout's tracked files for text pointing outside the project (references to the "
            "home itself, local paths outside the project, and repos of the home's owners that "
            "are not registered public projects) and refuse, listing each line with its rule and "
            "fix. Placeholders (~/ and at most one generic word, optionally followed by a <...> "
            "folder and anything after it) are not paths. "
            "It only queries, so it has no --dry-run.",
            width=79,
            break_on_hyphens=False,
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="search the index, what the next commit records, instead of the working tree's "
        "tracked files: the pre-commit hook's mode, so a leak is refused before it is committed",
    )
    parser.add_argument(
        "checkout",
        nargs="?",
        type=Path,
        help="a project's main checkout, or a ticket worktree path `kaizen ticket start` printed "
        "(default: the checkout the command runs in)",
    )
    parser.set_defaults(command=HomeCommand(_command))


def _command(args: argparse.Namespace, run: Runner, home: Home) -> None:
    leak_check_project(run, args.checkout, home=home, staged=args.staged)
