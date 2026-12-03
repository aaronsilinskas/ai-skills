"""Tests for home discovery: ``find_home`` over fixture homes built in ``tmp_path``."""

import pwd
from pathlib import Path
from types import SimpleNamespace

import pytest

from kaizen.shared.common import RefusalError
from kaizen.shared.home import find_home, fresh_home, fresh_marker
from kaizen.shared.version import Version

SEED_MARKER = (
    Path(__file__).resolve().parents[3] / "skills" / "setup-kaizen" / "seeds" / "home-marker.toml"
)
"""The marker setup-kaizen's marker.sh fills in for a new home."""

MARKER_TEXT = '[leak]\nown = ["acme/home", "/fixture/acme"]\n'


def _home(root: Path, marker: str = MARKER_TEXT, name: str = "kaizen.toml") -> Path:
    (root / "projects").mkdir(parents=True, exist_ok=True)
    (root / name).write_text(marker)
    return root


def test_a_marker_at_the_start_directory_is_the_home(tmp_path):
    root = _home(tmp_path / "home")

    home = find_home(root, {})

    assert home.root == root.resolve()
    assert home.registry == root.resolve() / "projects"
    assert home.leak_own == ("acme/home", "/fixture/acme")
    assert (home.leak_allow_paths, home.leak_allow_repos) == ((), ())


@pytest.mark.parametrize(
    "registry",
    ['registry = "projects"\n', 'registry = "elsewhere"\n', "registry = 3\n", 'registry = ""\n'],
    ids=["projects", "another folder", "not a string", "empty"],
)
def test_a_marker_setting_registry_to_any_value_finds_the_registry_in_projects(tmp_path, registry):
    root = _home(tmp_path / "home", registry + MARKER_TEXT)

    assert find_home(root, {}).registry == root.resolve() / "projects"


def test_a_home_without_a_projects_folder_is_refused_naming_it(tmp_path):
    root = tmp_path / "home"
    root.mkdir()
    (root / "kaizen.toml").write_text(MARKER_TEXT)

    with pytest.raises(RefusalError, match=r"registry folder(.|\n)*projects(.|\n)*fix:"):
        find_home(root, {})


def test_the_leak_allowlist_holds_the_paths_and_repos_the_marker_allows(tmp_path):
    tilde_path = "~" + "/tool-settings"
    marker = MARKER_TEXT + f'allow = ["{tilde_path}", "/opt/tool", "acme/archived"]\n'

    home = find_home(_home(tmp_path / "home", marker), {})

    assert home.leak_allow_paths == (tilde_path, "/opt/tool")
    assert home.leak_allow_repos == ("acme/archived",)


@pytest.mark.parametrize("value", ["true", "false", '"no"'])
def test_a_marker_setting_the_dropped_comment_only_switch_is_accepted(tmp_path, value):
    root = _home(tmp_path, f"auto_merge_comment_only = {value}\n" + MARKER_TEXT)

    assert find_home(root, {}).root == root.resolve()


def test_the_marker_is_found_from_a_subdirectory(tmp_path):
    root = _home(tmp_path / "home")
    (root / "src" / "deep").mkdir(parents=True)

    assert find_home(root / "src" / "deep", {}).root == root.resolve()


def test_kaizen_home_alone_finds_the_home_from_outside_its_tree(tmp_path):
    root = _home(tmp_path / "home")
    project = tmp_path / "project"
    project.mkdir()

    assert find_home(project, {"KAIZEN_HOME": str(root)}).root == root.resolve()


def test_kaizen_home_written_from_another_users_home_directory_finds_the_home(
    tmp_path, monkeypatch
):
    root = _home(tmp_path / "other" / "home")
    users = {"other": SimpleNamespace(pw_dir=str(tmp_path / "other"))}
    monkeypatch.setattr(pwd, "getpwnam", users.__getitem__)

    other_users_home = "~" + "other/home"

    assert find_home(tmp_path, {"KAIZEN_HOME": other_users_home}).root == root.resolve()


def test_kaizen_home_and_the_marker_agreeing_is_the_home(tmp_path):
    root = _home(tmp_path / "home")

    assert find_home(root, {"KAIZEN_HOME": str(root)}).root == root.resolve()


def test_kaizen_home_and_the_marker_disagreeing_is_refused_naming_only_kaizen_homes_root(tmp_path):
    first = _home(tmp_path / "first")
    second = _home(tmp_path / "second" / "deep")

    with pytest.raises(RefusalError) as refusal:
        find_home(second, {"KAIZEN_HOME": str(first)})

    message = str(refusal.value)
    assert f"KAIZEN_HOME names {first.resolve()}" in message
    assert f"fix: run kaizen from inside {first.resolve()}" in message
    assert "second" not in message


def test_a_git_worktree_of_another_repo_inside_kaizen_homes_tree_is_still_refused(tmp_path):
    root = _home(tmp_path / "home")
    other = _home(root / "nested")
    (other / ".git").write_text(f"gitdir: {tmp_path}/elsewhere/.git/worktrees/nested\n")

    with pytest.raises(RefusalError, match="KAIZEN_HOME"):
        find_home(other, {"KAIZEN_HOME": str(root)})


def test_neither_finding_a_home_is_refused_with_a_fix_naming_both(tmp_path):
    with pytest.raises(RefusalError, match=r"no home(.|\n)*fix:.*KAIZEN_HOME.*kaizen\.toml"):
        find_home(tmp_path, {})


def test_kaizen_home_naming_a_directory_without_a_marker_is_refused(tmp_path):
    with pytest.raises(RefusalError, match=r"KAIZEN_HOME(.|\n)*kaizen\.toml"):
        find_home(tmp_path, {"KAIZEN_HOME": str(tmp_path / "nowhere")})


@pytest.mark.parametrize(
    ("marker", "reason"),
    [
        ("leak = \n", "is not valid TOML"),
        ("", "missing 'leak.own'"),
        ("leak = 1\n", "'leak' must be a table"),
        ('[leak]\nown = "x"\n', "'leak.own' must be a list"),
        ('[leak]\nown = [""]\n', "'leak.own' must be a list"),
        ('[leak]\nown = []\nallow = "x"\n', "'leak.allow'"),
        ('[leak]\nown = []\nallow = ["x"]\n', "'leak.allow'"),
        ('[leak]\nown = []\nallow = ["/"]\n', "holds the home"),
    ],
    ids=[
        "bad toml",
        "no leak patterns",
        "leak not a table",
        "leak.own not a list",
        "empty leak pattern",
        "leak.allow not a list",
        "allowed entry neither a path nor a repo",
        "allowed path holds the home",
    ],
)
def test_a_malformed_marker_is_refused_naming_the_marker(tmp_path, marker, reason):
    root = _home(tmp_path / "home", marker)

    with pytest.raises(RefusalError, match=rf"kaizen\.toml(.|\n)*{reason}"):
        find_home(root, {})


def test_fresh_home_is_the_home_find_home_reads_from_the_fresh_marker(tmp_path):
    version = Version(1, 2, 3)
    marker = fresh_marker("acme/home", "/fixture/acme", version)
    root = _home(tmp_path / "home", marker).resolve()

    assert fresh_home(root, "acme/home", "/fixture/acme", version) == find_home(root, {})


def test_the_setup_kaizen_seed_marker_has_the_fresh_marker_leak_table_and_comments():
    seed = SEED_MARKER.read_text()
    fresh = fresh_marker("<owner>/<repo>", "<home path>", Version(1, 2, 3))

    assert seed[seed.index("[leak]") :] == fresh[fresh.index("[leak]") :]


def test_a_directory_holding_only_the_old_marker_name_is_not_a_home_and_draws_no_warning(
    tmp_path, capsys
):
    root = _home(tmp_path / "home", name="mw.toml")

    with pytest.raises(RefusalError, match="no home found"):
        find_home(root, {})

    assert capsys.readouterr().err == ""


def test_the_old_variable_name_is_ignored_without_a_warning(tmp_path, capsys):
    root = _home(tmp_path / "home")
    project = tmp_path / "project"
    project.mkdir()

    with pytest.raises(RefusalError, match="no home found"):
        find_home(project, {"MW_HOME": str(root)})

    assert capsys.readouterr().err == ""


def test_kaizen_home_alone_from_outside_its_tree_does_not_warn(tmp_path):
    root = _home(tmp_path / "home")
    project = tmp_path / "project"
    project.mkdir()
    warnings: list[str] = []

    find_home(project, {"KAIZEN_HOME": str(root)}, warnings.append)

    assert warnings == []
