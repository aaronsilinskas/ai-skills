"""Tests for the wrong-home refusal: every command that leak-checks a checkout refuses one the
home doesn't register, before any rule runs, and says how to run it under its own home.

git and gh are replaced by a recording runner, so no repo, network or GitHub is touched.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from kaizen.tests.ticket_shell import Shell

ELSEWHERE = Path("/fixture/elsewhere")
"""A checkout the fixture home doesn't register, as another home's project would be."""


def _body(tmp_path: Path) -> str:
    body = tmp_path / "body.md"
    body.write_text("Body.\n")
    return str(body)


def _spec(tmp_path: Path) -> str:
    spec = tmp_path / "spec.md"
    spec.write_text("# A spec\n\nBody.\n")
    return str(spec)


def _manifest(tmp_path: Path) -> str:
    (tmp_path / "a.md").write_text("Body.\n")
    manifest = tmp_path / "tickets.json"
    tickets = [{"key": "a", "title": "A ticket", "body_file": "a.md"}]
    manifest.write_text(json.dumps({"parent": 300, "tickets": tickets}))
    return str(manifest)


def _worktree(_: Path) -> str:
    return str(ELSEWHERE / "spec-25-fix-5-x")


ENTRY_POINTS: dict[str, Callable[[Path], list[str]]] = {
    "project leak-check": lambda t: ["project", "leak-check"],
    "project leak-check <checkout>": lambda t: ["project", "leak-check", str(ELSEWHERE)],
    "hook leak-check": lambda t: ["hook", "leak-check"],
    "issue publish": lambda t: ["issue", "publish", "--title", "T", "--body-file", _body(t)],
    "spec publish": lambda t: ["spec", "publish", _spec(t)],
    "spec start": lambda t: ["spec", "start", "25"],
    "spec integrate": lambda t: ["spec", "integrate", _worktree(t)],
    "spec ship": lambda t: ["spec", "ship", "25", "--title", "T", "--body-file", _body(t)],
    "ticket publish": lambda t: ["ticket", "publish", _manifest(t)],
    "ticket ship": lambda t: [
        "ticket",
        "ship",
        _worktree(t),
        "--title",
        "T",
        "--body-file",
        _body(t),
    ],
}


@pytest.mark.parametrize("argv", ENTRY_POINTS.values(), ids=ENTRY_POINTS.keys())
def test_a_checkout_the_home_does_not_register_is_refused_with_how_to_run_it_from_its_own_home(
    kaizen, tmp_path, capsys, argv
):
    shell = Shell(
        {
            ("rev-parse", "--show-toplevel"): f"{ELSEWHERE}\n",
            ("rev-parse", "--abbrev-ref", "HEAD"): "main\n",
            ("grep",): "docs/setup.md:3:see owner/home\n",
        }
    )

    assert kaizen(argv(tmp_path), run=shell) == 1

    err = capsys.readouterr().err
    assert f"refused: {ELSEWHERE}" in err
    assert "of one of this home's projects" in err
    assert "if it belongs to another home, run kaizen there, with KAIZEN_HOME set to" in err
    assert "leak check" not in err
    assert not shell.ran("grep")
    assert not shell.ran("gh")
