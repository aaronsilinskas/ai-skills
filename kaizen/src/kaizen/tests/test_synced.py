"""Tests for the **synced files**: what ``render`` writes for a fixture home."""

import re
from pathlib import Path

from kaizen.shared.home import REGISTRY, Home
from kaizen.shared.synced import render
from kaizen.tests.hook_config import KAIZEN_REPO_ITEM

ROOT = Path("/fixture/home")


LABELS = "docs/agents/workflow-labels.md"

DROPPED_NAMES = (
    "ticket compare",
    "`compare`",
    "PR footer",
    "pr_footer",
    "[[workflow_labels]]",
    "auto_merge_comment_only",
    "comment-only",
)
"""What this release drops, by name."""

DROPPED_FLAGS = ("--runs", "--local", "--ignore-blockers", "--wait-timeout", "--interval", "--log")
"""The options this release drops, each matched as a whole flag."""

SYNC_INSTRUCTION = "kaizen home sync"
"""The command the final sync's docs stop telling a home to run."""


def _home() -> Home:
    return Home(root=ROOT, registry=ROOT / REGISTRY, leak_own=("owner/home", str(ROOT)))


def _render(home: Home) -> dict[str, str]:
    return render(home)


def _listed_labels(text: str) -> list[str]:
    return [line.split("`")[1] for line in text.splitlines() if line.startswith("- `")]


def test_the_manifest_renders_every_synced_file_at_its_path_in_the_home():
    assert sorted(_render(_home())) == [
        "docs/agents/implement-spec.md",
        "docs/agents/implement.md",
        "docs/agents/issue-conventions.md",
        "docs/agents/pre-commit-hooks.md",
        "docs/agents/workflow-labels.md",
        "docs/agents/workflows.md",
    ]


def test_no_synced_file_takes_a_name_the_setup_skill_writes():
    names = {path.rsplit("/", 1)[1] for path in _render(_home())}

    assert names & {"issue-tracker.md", "triage-labels.md", "domain.md"} == set()


def test_each_synced_file_opens_with_the_synced_line_naming_the_overlay():
    first_lines = {path: text.splitlines()[0] for path, text in _render(_home()).items()}

    for path, line in first_lines.items():
        assert line.startswith("_Synced file"), path
        assert "`docs/agents/home-overlay.md`" in line, path


def test_the_synced_line_leaves_the_home_free_to_edit_its_copy():
    first_lines = [text.splitlines()[0] for text in _render(_home()).values()]

    assert [line for line in first_lines if "don't edit" in line] == []


def _mentions(text: str) -> list[str]:
    names = [name for name in (*DROPPED_NAMES, SYNC_INSTRUCTION) if name in text]
    flags = [flag for flag in DROPPED_FLAGS if re.search(re.escape(flag) + r"(?![\w-])", text)]
    return names + flags


def test_no_synced_file_names_what_the_release_drops_or_home_sync():
    rendered = _render(_home())

    assert {path: _mentions(text) for path, text in rendered.items() if _mentions(text)} == {}


def test_the_implement_doc_compares_against_the_base_in_a_temporary_worktree():
    implement = _render(_home())["docs/agents/implement.md"]
    section = implement.split("## Comparing against the base\n", 1)[1].split("\n## ", 1)[0]

    assert "`kaizen ticket diff <worktree> --base`" in section
    assert "worktree add --detach" in section
    assert "worktree remove" in section


def test_the_synced_files_name_the_registry_folder():
    rendered = _render(_home())

    assert "`projects/` page name" in rendered["docs/agents/implement.md"]


def test_the_labels_doc_lists_the_default_set():
    listed = _listed_labels(_render(_home())[LABELS])

    assert listed == [
        "needs-triage",
        "needs-info",
        "ready-for-agent",
        "ready-for-human",
        "wontfix",
        "idea",
        "spec",
        "wayfinder:map",
        "wayfinder:research",
        "wayfinder:prototype",
        "wayfinder:grilling",
        "wayfinder:task",
    ]


def test_the_workflows_doc_says_the_synced_files_are_the_homes_own_copies():
    workflows = _render(_home())["docs/agents/workflows.md"]

    assert "\n## Syncing\n" not in workflows
    assert "the home's own copies" in workflows
    assert "home overlay" in workflows


def test_the_hooks_doc_lists_every_kaizen_hook_entry_exactly():
    hooks_doc = _render(_home())["docs/agents/pre-commit-hooks.md"]

    assert f"```yaml\nrepos:\n{KAIZEN_REPO_ITEM}```\n" in hooks_doc
