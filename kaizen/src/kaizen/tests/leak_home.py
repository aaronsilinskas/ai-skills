"""The fixture home the leak check's tests judge text in, with a user directory under
``tmp_path`` so ``~`` never means the real home directory."""

from pathlib import Path

from kaizen.shared.home import Home
from kaizen.shared.registry import Project, resolve


def leak_user(tmp_path: Path) -> Path:
    """The user's home directory: ``~`` in checked text means this."""
    return tmp_path / "Users" / "someone"


def leak_home(user: Path) -> Home:
    """A home at ``dev/home`` in *user*'s directory, registering the public ``proto``
    (``dev/proto``, ``owner/proto``, worktrees under ``trees/proto``) and the private ``site``
    (``work/site``, ``owner/site``, worktrees under ``trees/site``), both also in *user*'s
    directory."""
    root = user / "dev" / "home"
    projects = root / "projects"
    projects.mkdir(parents=True)
    proto = f"path: {user}/dev/proto\ngithub: owner/proto\npublic: true\n"
    proto += f"worktree_root: {user}/trees/proto\n"
    (projects / "proto.md").write_text(f"---\n{proto}---\n")
    site = f"path: {user}/work/site\ngithub: owner/site\npublic: false\n"
    (projects / "site.md").write_text(f"---\n{site}worktree_root: {user}/trees/site\n---\n")
    return Home(root=root, registry=projects, leak_own=("owner/home",))


def leak_project(home: Home, name: str = "proto") -> Project:
    """The registered project *name* in *home* whose text is checked: ``proto`` is public,
    ``site`` private."""
    return resolve(name, home.registry)
