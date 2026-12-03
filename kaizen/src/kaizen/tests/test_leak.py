"""Tests for the **leak check**'s rules on text bound for GitHub, such as a PR or issue body.

The text is judged inside a fixture home whose user directory is under ``tmp_path``, so ``~``
never means the real home directory. The same rules run against a real git checkout in
``test_leak_git.py``.
"""

from pathlib import Path

import pytest

from kaizen.shared.common import RefusalError
from kaizen.shared.home import Home
from kaizen.shared.leak import leak_check_text
from kaizen.tests.leak_home import leak_home, leak_project, leak_user
from kaizen.tests.ticket_shell import TILDE


@pytest.fixture
def user(tmp_path: Path) -> Path:
    return leak_user(tmp_path)


@pytest.fixture
def home(user: Path) -> Home:
    return leak_home(user)


def _text_refused(home: Home, user: Path, texts: dict[str, str]) -> str:
    with pytest.raises(RefusalError) as refusal:
        leak_check_text(texts, home, project=leak_project(home), user_home=user)
    return str(refusal.value)


def test_text_pointing_outside_the_project_is_refused_naming_the_text_line_rule_and_fix(home, user):
    texts = {"PR title": "Fix it", "PR body": f"Why.\nsee {TILDE}/dev/elsewhere and owner/site\n"}

    refusal = _text_refused(home, user, texts)

    assert "leak check: text for GitHub points outside this project" in refusal
    assert f"PR body line 2: outside path {TILDE}/dev/elsewhere (fix: remove it, write it as" in (
        refusal
    )
    assert "PR body line 2: private repo owner/site (fix: remove it, or add it to" in refusal
    assert "register" not in refusal
    assert "PR title" not in refusal


def test_an_own_reference_in_text_is_refused_for_a_public_project(home, user):
    refusal = _text_refused(home, user, {"issue body": "part of owner/home\n"})

    assert "issue body line 1: own reference owner/home" in refusal


def test_a_private_project_passes_text_every_rule_refuses(home, user):
    text = f"part of owner/home, see {TILDE}/dev/elsewhere and owner/secret\n"

    leak_check_text({"issue body": text}, home, project=leak_project(home, "site"), user_home=user)


def test_text_naming_only_the_project_public_repos_placeholders_and_third_parties_passes(
    home, user
):
    text = f"{TILDE}/dev/proto/src, {TILDE}/<dir>/x, owner/proto#4 and astral-sh/uv\n"

    leak_check_text({"PR body": text}, home, project=leak_project(home), user_home=user)
