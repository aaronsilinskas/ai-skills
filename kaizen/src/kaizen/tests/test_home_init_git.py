"""Tests for ``kaizen home init``'s leak check against real git, in a fresh repo in ``tmp_path``.

``origin`` is only a URL: init reads it and never fetches, so nothing touches GitHub.
"""

from pathlib import Path

from kaizen.shared.cli import main
from kaizen.tests.real_git import git
from kaizen.tests.ticket_shell import TILDE


def _fresh_repo(tmp_path: Path) -> Path:
    root = tmp_path / "user" / "work" / "newhome"
    root.mkdir(parents=True)
    git("init", "-q", "-b", "main", root)
    git("-C", root, "config", "user.name", "Test")
    git("-C", root, "config", "user.email", "test@example.com")
    git("-C", root, "remote", "add", "origin", "https://github.com/acme/newhome.git")
    return root


def _init(tmp_path: Path, root: Path) -> int:
    return main(["home", "init"], cwd=root, env={"HOME": str(tmp_path / "user")})


def test_a_new_private_home_with_a_committed_outside_path_passes_without_a_leak_check(
    tmp_path, capsys
):
    root = _fresh_repo(tmp_path)
    (root / "notes.md").write_text(f"# Notes\n\nsee {TILDE}/elsewhere/plans\n")
    git("-C", root, "add", "notes.md")
    git("-C", root, "commit", "-q", "-m", "Add notes")

    assert _init(tmp_path, root) == 0

    out = capsys.readouterr().out.splitlines()
    assert "leak check skipped: the project is private, so it has nothing to check" in out
    assert not any("notes.md" in line for line in out)
