"""Tests for the **leak check**'s rules, run against a real git checkout.

Each test commits text to a fresh repo under ``tmp_path`` and runs the check with the real
runner, inside a fixture home whose user directory is also under ``tmp_path``, so ``~`` never
means the real home directory.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from kaizen.shared.common import RefusalError, run_subprocess
from kaizen.shared.home import Home
from kaizen.shared.leak import leak_check
from kaizen.shared.registry import Project
from kaizen.tests.leak_home import leak_home, leak_project, leak_user
from kaizen.tests.real_git import git
from kaizen.tests.ticket_shell import TILDE


@pytest.fixture
def user(tmp_path: Path) -> Path:
    return leak_user(tmp_path)


@pytest.fixture
def home(user: Path) -> Home:
    return leak_home(user)


@pytest.fixture
def proto(home: Home) -> Project:
    return leak_project(home)


def _checkout(tmp_path: Path, text: str, name: str = "notes.md") -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / name).write_text(text)
    git("-C", repo, "init", "-q")
    git("-C", repo, "add", ".")
    return repo


def _check(tmp_path: Path, home: Home, user: Path, text: str, project: str = "proto") -> None:
    repo = _checkout(tmp_path, text)
    leak_check(repo, home, run_subprocess, project=leak_project(home, project), user_home=user)


def _refused(tmp_path, home, user, text) -> str:
    with pytest.raises(RefusalError) as refusal:
        _check(tmp_path, home, user, text)
    return str(refusal.value)


def test_a_tilde_path_outside_the_project_is_refused_naming_file_line_rule_and_fix(
    tmp_path, home, user
):
    refusal = _refused(tmp_path, home, user, f"intro\nsee {TILDE}/dev/elsewhere/notes\n")

    assert (
        f"notes.md:2: outside path {TILDE}/dev/elsewhere/notes (fix: remove it, write it as a"
        " placeholder such as ~/<dir>/<name>, or add it to leak.allow in the home's kaizen.toml)"
    ) in refusal
    assert "register" not in refusal


@pytest.mark.parametrize(
    ("text", "path"),
    [
        ("open file://{user}/private/plans.md", "{user}/private/plans.md"),
        ("alias @{user}/private/src", "{user}/private/src"),
        ("glued/{user}/private/x", "{user}/private/x"),
        ("glued{user}/private/x", "{user}/private/x"),
        ("glued/{tilde}/private/x", "{tilde}/private/x"),
    ],
    ids=[
        "file URL",
        "after @",
        "user path after /",
        "user path after a letter",
        "tilde after /",
    ],
)
def test_an_outside_path_is_found_whatever_comes_before_it(tmp_path, home, user, text, path):
    text, path = (t.format(user=user, tilde=TILDE) for t in (text, path))

    refusal = _refused(tmp_path, home, user, text + "\n")

    assert f"notes.md:1: outside path {path} (fix:" in refusal


@pytest.mark.parametrize(
    ("text", "repo"),
    [
        ("see https://github.com/owner/secret/pull/3", "owner/secret"),
        ("fixed in Owner/Secret#12.", "Owner/Secret"),
        ("see https://github.com/owner/site/issues/2", "owner/site"),
    ],
    ids=["unregistered, in a link", "unregistered, bare", "registered private project"],
)
def test_a_repo_of_a_home_owner_that_is_not_a_public_project_is_refused_as_private(
    tmp_path, home, user, text, repo
):
    refusal = _refused(tmp_path, home, user, text + "\n")

    assert f"notes.md:1: private repo {repo} (fix: remove it, or add it to leak.allow in the" in (
        refusal
    )
    assert "register" not in refusal


@pytest.mark.parametrize(
    "path",
    [
        "{tilde}/dev/home/docs/index.md",
        "{tilde}/work/site/README.md",
        "{user}/work/site",
        "{tilde}/trees/site/fix-3-thing",
        "{tilde}/dev/proto-old/x",
        "{user}/private/plans.md",
        "{tilde}/dev/real/<name>",
        "{user}/<dir>/notes",
    ],
    ids=[
        "the home root",
        "another project",
        "another project, absolute",
        "another project's worktree root",
        "a sibling of the project",
        "under the user's home directory",
        "real folders before a <...> folder",
        "the user's home directory before a <...> folder",
    ],
)
def test_a_path_outside_the_project_is_refused_even_when_the_home_registers_it(
    tmp_path, home, user, path
):
    path = path.format(user=user, tilde=TILDE)

    refusal = _refused(tmp_path, home, user, f"see {path}\n")

    assert f"notes.md:1: outside path {path} (fix:" in refusal


@pytest.mark.parametrize(
    "text",
    [
        "{tilde}/<dir>/example",
        "{tilde}/dev/<project>/src/main.py",
        "{tilde}/dev",
        "{tilde}/dev/... and {tilde}/... and ~/ hold it",
        "see ~/… for the path",
    ],
    ids=[
        "a <...> folder",
        "a <...> folder under one word",
        "one word",
        "one word or none before an ellipsis",
        "nothing before an ellipsis",
    ],
)
def test_a_placeholder_path_is_not_a_path(tmp_path, home, user, text):
    _check(tmp_path, home, user, text.format(user=user, tilde=TILDE) + "\n")


@pytest.mark.parametrize(
    "text",
    [
        "{tilde}/dev/proto/src/main.py",
        "{user}/dev/proto",
        "{tilde}/trees/proto/fix-3-thing",
        "owner/proto#4 and https://github.com/owner/proto.git",
        "third/party and https://github.com/astral-sh/uv",
        "ends with owner/proto.",
        "s.replace(/~~/g, '').replace(/~(.*?)~/g, '$1')",
    ],
    ids=[
        "the project's path",
        "the project's path, absolute",
        "the project's worktree root",
        "a registered public project's repo",
        "third-party owners",
        "a public repo before a full stop",
        "tilde in a regex",
    ],
)
def test_text_naming_only_the_project_public_repos_and_third_parties_passes(
    tmp_path, home, user, text
):
    _check(tmp_path, home, user, text.format(user=user, tilde=TILDE) + "\n")


def test_paths_and_repos_the_home_allows_pass(tmp_path, home, user):
    home = replace(
        home,
        leak_allow_paths=(f"{TILDE}/.tool", f"{user}/Library/Tool"),
        leak_allow_repos=("owner/archived",),
    )
    text = f"{TILDE}/.tool/settings.json, {user}/Library/Tool/x and github.com/owner/archived\n"

    _check(tmp_path, home, user, text)


def test_an_allowed_path_covers_only_what_is_under_it(tmp_path, home, user):
    home = replace(home, leak_allow_paths=(f"{TILDE}/.tool",))

    refusal = _refused(tmp_path, home, user, f"{TILDE}/.toolbox/x\n")

    assert f"outside path {TILDE}/.toolbox/x" in refusal


def test_an_own_reference_is_refused_in_a_public_project(tmp_path, home, user):
    refusal = _refused(tmp_path, home, user, "part of owner/home\n")

    assert "notes.md:1: own reference owner/home" in refusal
    assert "name skills instead of linking the home's files" in refusal


def test_a_private_project_passes_files_every_rule_refuses_and_says_it_checked_nothing(
    tmp_path, home, user
):
    repo = _checkout(tmp_path, f"part of owner/home, see {TILDE}/dev/elsewhere and owner/secret\n")

    site = leak_project(home, "site")

    assert leak_check(repo, home, run_subprocess, project=site, user_home=user) is False


def test_every_offending_line_is_listed(tmp_path, home, user):
    text = f"{TILDE}/a/b\nfine\nowner/nope and {TILDE}/c/d\n"

    refusal = _refused(tmp_path, home, user, text)

    assert f"notes.md:1: outside path {TILDE}/a/b" in refusal
    assert "notes.md:3: private repo owner/nope" in refusal
    assert f"notes.md:3: outside path {TILDE}/c/d" in refusal


def test_an_outside_path_naming_a_home_owner_is_reported_once_as_a_path(tmp_path, home, user):
    refusal = _refused(tmp_path, home, user, f"see {TILDE}/src/owner/secret\n")

    assert f"outside path {TILDE}/src/owner/secret" in refusal
    assert "private repo" not in refusal


def test_a_clean_checkout_passes(tmp_path, home, user):
    _check(tmp_path, home, user, "nothing to see\n")


def test_given_a_revision_it_searches_that_commits_tree(tmp_path, home, user, proto):
    repo = _checkout(tmp_path, f"see {TILDE}/outside/x\n")
    author = ("-c", "user.name=t", "-c", "user.email=t@t")
    git("-C", repo, *author, "commit", "-q", "-m", "c")
    (repo / "notes.md").write_text("clean now\n")
    git("-C", repo, *author, "commit", "-q", "-am", "clean")

    leak_check(repo, home, run_subprocess, project=proto, user_home=user)
    with pytest.raises(RefusalError, match=rf"notes\.md:1: outside path {TILDE}/outside/x"):
        leak_check(repo, home, run_subprocess, "HEAD~1", project=proto, user_home=user)


def _staged_and_working_tree(tmp_path: Path, staged: str, working: str) -> Path:
    """A checkout whose ``notes.md`` holds *staged* in the index and *working* on disk."""
    repo = _checkout(tmp_path, staged)
    (repo / "notes.md").write_text(working)
    return repo


def test_staged_it_searches_the_index_not_the_working_tree(tmp_path, home, user, proto):
    repo = _staged_and_working_tree(tmp_path, f"see {TILDE}/outside/x\n", "clean now\n")

    with pytest.raises(RefusalError) as refusal:
        leak_check(repo, home, run_subprocess, project=proto, staged=True, user_home=user)
    assert str(refusal.value).startswith(
        "leak check: committed text points outside this project:\n"
        f"  notes.md:1: outside path {TILDE}/outside/x (fix: remove it"
    )


def test_staged_it_ignores_a_leak_only_in_the_working_tree(tmp_path, home, user, proto):
    repo = _staged_and_working_tree(tmp_path, "clean\n", f"see {TILDE}/outside/x\n")

    leak_check(repo, home, run_subprocess, project=proto, staged=True, user_home=user)


def test_staged_and_a_revision_together_are_a_programming_error(tmp_path, home, user, proto):
    repo = _checkout(tmp_path, "clean\n")

    with pytest.raises(ValueError, match="staged"):
        leak_check(
            repo,
            home,
            run_subprocess,
            "HEAD",
            project=proto,
            staged=True,
            user_home=user,
        )
