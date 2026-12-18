"""The fixture home the leak check's tests run the scripts in.

Everything lives in a temporary folder: the user's home directory, which ``~`` means in checked
text, the home, and the projects' checkouts. The scripts run with an environment built by
``env()``: ``PATH``, this fixture's ``HOME`` and ``LEAK_CHECK_HOME``, and ``GIT_CONFIG_NOSYSTEM``,
so no real home or git config is ever read.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

TILDE = "~"
"""Joined to a path at run time, so a test's fixture paths aren't themselves paths outside a
project, for a leak check run on this repo to refuse."""

HOME_FILE_TEXT = '[leak]\nown = ["owner/home"]\n'


class LeakHomeTest(unittest.TestCase):
    """A test with a fixture home at ``dev/home`` in the user's directory, registering the public
    ``proto`` (``dev/proto``, ``owner/proto``) and the private ``site`` (``work/site``,
    ``owner/site``)."""

    def setUp(self) -> None:
        tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, tmp)
        self.tmp = tmp
        self.user = tmp / "Users" / "someone"
        self.home = self.user / "dev" / "home"
        self.proto = self.user / "dev" / "proto"
        self.site = self.user / "work" / "site"
        projects = self.home / "projects"
        projects.mkdir(parents=True)
        proto = f"path: {self.user}/dev/proto\ngithub: owner/proto\npublic: true\n"
        (projects / "proto.md").write_text(f"---\n{proto}---\n")
        site = f"path: {self.user}/work/site\ngithub: owner/site\npublic: false\n"
        (projects / "site.md").write_text(f"---\n{site}---\n")
        self.write_home_file(HOME_FILE_TEXT)

    def write_home_file(self, text: str, name: str = "leak-check.toml") -> None:
        (self.home / name).write_text(text)

    def env(self, **extra: str) -> dict[str, str]:
        """The scripts' environment: the fixture user's ``HOME`` and the home in
        ``LEAK_CHECK_HOME``, unless *extra* replaces it (an empty value drops it)."""
        env = {"PATH": os.environ["PATH"], "HOME": str(self.user), "GIT_CONFIG_NOSYSTEM": "1"}
        env["LEAK_CHECK_HOME"] = str(self.home)
        env.update(extra)
        return {key: value for key, value in env.items() if value}

    def repo(self, path: Path, text: str = "", name: str = "notes.md") -> Path:
        """A git repo at *path* whose tracked ``notes.md`` (or *name*) holds *text*, staged and
        not committed."""
        path.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text)
        self.git(path, "init", "-q")
        self.git(path, "add", ".")
        return path

    def linked_worktree(self, main: Path, worktree: Path, text: str = "clean\n") -> Path:
        """A linked git worktree at *worktree* of a new repo at *main*, with one commit, its
        ``notes.md`` holding *text*, staged and not committed."""
        self.repo(main, "clean\n")
        self.git(main, "commit", "-q", "-m", "init")
        self.git(main, "worktree", "add", "-q", str(worktree))
        (worktree / "notes.md").write_text(text)
        self.git(worktree, "add", "notes.md")
        return worktree

    def git(self, repo: Path, *args: str) -> None:
        author = ("-c", "user.name=t", "-c", "user.email=t@t")
        subprocess.run(["git", "-C", str(repo), *author, *args], check=True, env=self.env())

    def run_script(
        self,
        script: str,
        *args: str,
        cwd: Path | None = None,
        stdin: str = "",
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Runs ``scripts/<script>.sh`` whole, from *cwd* (default: ``proto``'s checkout)."""
        return subprocess.run(
            ["sh", str(SCRIPTS / f"{script}.sh"), *args],
            cwd=cwd or self.proto,
            input=stdin,
            capture_output=True,
            text=True,
            env=env or self.env(),
        )

    def check(self, text: str, project: str = "proto") -> subprocess.CompletedProcess[str]:
        """The ``checkout`` script's run on a checkout of *project* holding *text*."""
        checkout = self.proto if project == "proto" else self.site
        self.repo(checkout, text)
        return self.run_script("checkout", cwd=checkout)

    def assert_passes(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_refused(self, result: subprocess.CompletedProcess[str]) -> str:
        """Asserts *result* is a refusal and returns its message."""
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        lines = result.stderr.splitlines()
        self.assertTrue(any(line.startswith("refused: ") for line in lines), result.stderr)
        return result.stderr
