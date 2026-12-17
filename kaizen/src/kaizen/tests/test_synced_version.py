"""Tests for the **synced version**: every command that needs a home compares the version its
marker records with the running version. Driven through ``main`` with the running version passed
in, so no install is needed."""

from pathlib import Path

import pytest

from kaizen.shared.cli import main
from kaizen.tests.ticket_shell import Shell, cli_home


def _kaizen(home: Path, *argv: str, version: str = "1.2.3") -> int:
    return main(list(argv), run=Shell({}), cwd=home, env={}, version=version)


def _home(tmp_path: Path, synced_version: str | None = "1.2.3") -> Path:
    """The fixture home, its marker recording *synced_version* (none when ``None``)."""
    return cli_home(tmp_path, synced_version=synced_version)


def _warnings(err: str) -> list[str]:
    return [line for line in err.splitlines() if line.startswith("warning:")]


@pytest.mark.parametrize("running", ["1.2.3", "1.10.0"], ids=["same", "newer-install"])
def test_a_command_on_the_synced_or_a_newer_install_does_not_warn(tmp_path, capsys, running):
    home = _home(tmp_path, "1.2.3")

    _kaizen(home, "spec", "status", "7", version=running)

    assert _warnings(capsys.readouterr().err) == []


def test_a_command_in_a_home_with_no_synced_version_does_not_warn(tmp_path, capsys):
    home = _home(tmp_path, None)

    _kaizen(home, "spec", "status", "7")

    assert _warnings(capsys.readouterr().err) == []


def test_an_older_install_is_refused_with_the_upgrade_fix_before_the_command_runs(tmp_path, capsys):
    home = _home(tmp_path, "1.10.0")

    assert _kaizen(home, "spec", "status", "7", version="1.9.9") == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(
        "refused: kaizen 1.9.9 is older than this home's synced version 1.10.0\n"
        "  fix: uv tool install kaizen-kit@latest\n"
    )


@pytest.mark.parametrize("running", ["1.2.3.dev0", "1.2", "local"])
def test_a_running_version_that_is_not_x_y_z_warns_once_and_skips_the_comparison(
    tmp_path, capsys, running
):
    home = _home(tmp_path, "9.9.9")

    _kaizen(home, "spec", "status", "7", version=running)

    err = capsys.readouterr().err
    assert _warnings(err) == [
        f"warning: kaizen's version {running} is not X.Y.Z, such as a local build's, so this"
        " home's synced version is not compared with it"
    ]
    assert "older than this home's synced version" not in err


def test_a_recorded_version_that_is_not_x_y_z_is_refused_as_a_malformed_marker(tmp_path, capsys):
    home = _home(tmp_path, "soon")

    assert _kaizen(home, "spec", "status", "7") == 1

    assert "'synced_version' must be a version X.Y.Z" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [["--help"], ["spec", "--help"], ["spec", "status", "--help"]])
def test_help_skips_the_check(tmp_path, capsys, argv):
    home = _home(tmp_path, "9.9.9")

    with pytest.raises(SystemExit):
        _kaizen(home, *argv, version="1.0.0")

    assert capsys.readouterr().err == ""
