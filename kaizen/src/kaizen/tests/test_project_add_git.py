"""Tests for ``kaizen project add`` against real git, from the fixture home ``cli_home`` builds in
``tmp_path``.

``origin`` is only a URL and the flags settle ``public``, so nothing touches GitHub.
"""

from pathlib import Path

from kaizen.shared.cli import main
from kaizen.shared.registry import resolve
from kaizen.tests.real_git import git
from kaizen.tests.ticket_shell import cli_home


def _repo(root: Path, origin: str) -> Path:
    root.mkdir(parents=True)
    git("init", "-q", "-b", "main", root)
    git("-C", root, "remote", "add", "origin", origin)
    return root


def test_an_added_project_is_a_page_every_command_reads(tmp_path, monkeypatch):
    user = tmp_path / "user"
    monkeypatch.setenv("HOME", str(user))
    env = {"HOME": str(user)}
    home = cli_home(user / "work")
    tool = _repo(user / "work" / "tool", "git@github.com:acme/tool.git")
    (tool / "src").mkdir()
    (tool / "src" / "a.py").write_text("")
    git("-C", tool, "add", "src/a.py")

    code = main(
        ["project", "add", "tool", str(tool), "--private", "--check", "none"], cwd=home, env=env
    )

    assert code == 0
    project = resolve("tool", home / "projects")
    assert (project.path, project.github, project.public) == (tool.resolve(), "acme/tool", False)


def test_a_folder_outside_any_checkout_is_refused(tmp_path, capsys):
    home = cli_home(tmp_path / "user" / "work")
    loose = tmp_path / "loose"
    loose.mkdir()

    code = main(["project", "add", "loose", str(loose), "--private"], cwd=home, env={})

    assert code == 1
    assert f"{loose.resolve()} is not a git checkout" in capsys.readouterr().err
