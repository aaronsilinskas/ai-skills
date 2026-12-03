"""The **leak check**: run on a project's checkout before any push or PR publishes it.

It refuses committed text that points outside the project (see
``docs/adr/0002-homes-never-reference-each-other.md``). It guards public text only
(``docs/adr/0006-leak-check-guards-public-text-only.md``): callers pass the project, and the
decision to skip a private one is made here alone. Each rule is an allowlist built from the
project's and the home's facts: a search finds candidates, and whatever they don't cover is
refused.

- *own reference*: one of the home's own leak patterns.
- *outside path*: a local absolute path, ``~/`` or the user's home directory followed by more,
  that is under neither the project's path, its worktree root nor a path the home allows. The
  home root and other registered projects are outside too. Placeholders (``~/`` and at most one
  generic word, optionally followed by a ``<...>`` folder and anything after it) are not paths.
- *private repo*: ``<owner>/<repo>``, bare or in a github.com link, whose owner is one a
  registered project's ``github`` names but whose repo is neither a registered public project nor
  allowed. Registering a private repo doesn't make its name safe to publish. Third-party owners
  are never flagged.
"""

import re
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from kaizen.shared.common import RefusalError, Runner
from kaizen.shared.home import MARKER, Home
from kaizen.shared.registry import Project, all_projects

_FIX_BY_ALLOWING = f"add it to leak.allow in the home's {MARKER}"


class Rule(Enum):
    """A leak rule: its name in a refusal, and the fix the refusal gives."""

    OWN_REFERENCE = ("own reference", "remove it (name skills instead of linking the home's files)")
    OUTSIDE_PATH = (
        "outside path",
        f"remove it, write it as a placeholder such as ~/<dir>/<name>, or {_FIX_BY_ALLOWING}",
    )
    PRIVATE_REPO = ("private repo", f"remove it, or {_FIX_BY_ALLOWING}")

    def __init__(self, label: str, fix: str) -> None:
        self.label = label
        self.fix = fix


# What may come just before a ``~/`` path: the start of a word in prose, markup, code or a
# setting, or a ``/`` or ``@`` it is glued to, as in a ``file://`` URL or an ``@`` alias. A
# ``~/`` after anything else, such as ``/~(.*?)~/g`` in a regex or minified code, names no path.
# The user's home directory is specific enough to be found after anything. What ends a path:
_TILDE_START = r"""\s'"`(\[{<=:,/@"""
_PATH_END = r"""\s'"`<>()\[\]{},;:*|\\"""
# A ``<...>`` folder, which a path holds only right after a ``/``, and a path that is ``~/`` and
# at most one word: placeholders, not paths. A path with a ``<...>`` folder is a placeholder only
# when what comes before that folder is one too, so real folder names before it are still found.
_PLACEHOLDER_FOLDER = rf"(?<=/)<[^/{_PATH_END}]+>"
_ONE_WORD_PLACEHOLDER = re.compile(r"~(?:/[A-Za-z]*)?")


@dataclass(frozen=True)
class _Rules:
    """The rules a project runs, built from one home's facts."""

    own: tuple[str, ...]
    owners: tuple[str, ...]
    user_home: Path
    allowed_paths: tuple[Path, ...]
    allowed_repos: frozenset[str]

    @classmethod
    def for_project(cls, project: Project, home: Home, user_home: Path) -> "_Rules":
        projects = all_projects(home.registry)
        paths = [project.path, project.worktree_root, *home.leak_allow_paths]
        public_repos = [p.github for p in projects if p.public]
        return cls(
            own=home.leak_own,
            owners=tuple(sorted({p.github.split("/")[0].lower() for p in projects})),
            user_home=user_home,
            allowed_paths=tuple(_absolute(str(path), user_home) for path in paths),
            allowed_repos=frozenset(
                repo.lower() for repo in [*public_repos, *home.leak_allow_repos]
            ),
        )

    @property
    def literals(self) -> list[str]:
        """The fixed strings every candidate line holds one of, matched case-insensitively."""
        return [*self.own, "~/", f"{self.user_home}/", *(f"{owner}/" for owner in self.owners)]

    def findings(self, text: str) -> list[tuple[Rule, str]]:
        """``(rule, match)`` for each reference in the line *text* the home doesn't cover."""
        found = [(Rule.OWN_REFERENCE, pattern) for pattern in self.own if pattern in text]
        home = re.escape(str(self.user_home))
        paths = re.compile(
            rf"(?:(?<![^{_TILDE_START}])~|{home})/(?:{_PLACEHOLDER_FOLDER}|[^{_PATH_END}])*"
        )
        for path in map(_trim, paths.findall(text)):
            if not _placeholder(path) and not self._path_allowed(path):
                found.append((Rule.OUTSIDE_PATH, path))
        if self.owners:
            # A local path is judged by the path rule alone, never also as a repo.
            outside_paths = paths.sub(" ", text)
            owners = "|".join(map(re.escape, self.owners))
            for repo in re.findall(rf"(?<![\w.-])(?:{owners})/[\w.-]+", outside_paths, re.I):
                repo = _trim(repo).removesuffix(".git")
                if "/" in repo and repo.lower() not in self.allowed_repos:
                    found.append((Rule.PRIVATE_REPO, repo))
        return found

    def _path_allowed(self, path: str) -> bool:
        absolute = _absolute(path, self.user_home)
        return any(absolute.is_relative_to(allowed) for allowed in self.allowed_paths)


def leak_check(
    checkout: Path,
    home: Home,
    run: Runner,
    revision: str | None = None,
    *,
    project: Project,
    staged: bool = False,
    user_home: Path | None = None,
) -> bool:
    """Refuses, listing each offending file, line, rule and fix, when a public *project*'s
    *checkout* has files pointing outside it. Returns whether it checked: a private project is
    never checked, so it returns ``False`` without searching.

    It searches the tracked files of *checkout*'s working tree; given *revision*, that commit's
    tree, for a push of a commit that is not checked out; or, when *staged*, the index, for a
    commit about to be made. *user_home* is what ``~`` means (default: the current user's home
    directory).
    """
    if staged and revision:
        raise ValueError("leak_check: pass a revision or staged, not both")
    if not project.public:
        return False
    rules = _Rules.for_project(project, home, user_home or Path.home())
    lines = _candidates(checkout, run, revision, staged, rules.literals)
    _refuse(_findings(rules, lines), "committed text", "fix each line as it says, then commit")
    return True


def leak_check_text(
    texts: Mapping[str, str],
    home: Home,
    *,
    project: Project,
    user_home: Path | None = None,
) -> None:
    """Refuses, listing each offending text, line, rule and fix, when text ``kaizen`` is about to
    send to a public *project*'s GitHub repo points outside it: the same rules as ``leak_check``,
    run before any ``gh`` call. Text for a private project is never checked.

    *texts* maps what each text is (such as ``"PR body"``) to the text.
    """
    if not project.public:
        return
    rules = _Rules.for_project(project, home, user_home or Path.home())
    lines = [
        (f"{label} line {number}", line)
        for label, text in texts.items()
        for number, line in enumerate(text.splitlines(), 1)
    ]
    _refuse(_findings(rules, lines), "text for GitHub", "fix each line as it says, then rerun")


def leak_outcome(checked: bool, where: str = "") -> str:
    """The line a command prints after ``leak_check`` returned *checked*, naming *where* it
    searched (such as ``"in origin/main"``)."""
    where = f" {where}" if where else ""
    if checked:
        return f"leak check found nothing{where}"
    return f"leak check skipped{where}: the project is private, so it has nothing to check"


class LeakFoundError(RefusalError):
    """The leak check's refusal: text points outside the project. A caller that reports findings
    instead of failing catches it and reads ``findings``."""

    def __init__(self, what: str, findings: list[str], fix: str) -> None:
        super().__init__(
            f"leak check: {what} points outside this project:\n"
            + "\n".join(f"  {finding}" for finding in findings),
            fix,
        )
        self.findings = findings
        """One line per finding: where it is, its rule and match, and the rule's fix."""


def _findings(rules: _Rules, lines: list[tuple[str, str]]) -> list[str]:
    """One finding for each reference *rules* find in the ``(where, text)`` *lines*."""
    return [
        _finding(where, rule, match)
        for where, text in lines
        for rule, match in rules.findings(text)
    ]


def _finding(where: str, rule: Rule, match: str) -> str:
    return f"{where}: {rule.label} {match} (fix: {rule.fix})"


def _refuse(findings: list[str], what: str, fix: str) -> None:
    if findings:
        raise LeakFoundError(what, findings, fix)


def _candidates(
    checkout: Path, run: Runner, revision: str | None, staged: bool, literals: list[str]
) -> list[tuple[str, str]]:
    """``(file:line, text)`` for each tracked line holding one of *literals*, matched
    case-insensitively, since GitHub owners are; the rules decide which lines are refused."""
    patterns = [arg for literal in literals for arg in ("-e", literal)]
    source = ["--cached"] if staged else []
    cmd = ["git", "-C", str(checkout), "grep", *source, "-n", "-I", "-F", "-i", *patterns]
    try:
        out = run(cmd + ([revision] if revision else []))
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:  # git grep exits 1 when nothing matches
            raise
        return []
    lines = []
    for line in out.splitlines():
        if revision:
            line = line.removeprefix(f"{revision}:")
        file, number, text = line.split(":", 2)
        lines.append((f"{file}:{number}", text))
    return lines


def _trim(match: str) -> str:
    """*match* without the full stop, slash or ellipsis (``...`` or ``…``) that ends it in prose."""
    return match.rstrip("./…")


def _placeholder(path: str) -> bool:
    """Whether *path* shows a path's shape rather than naming one."""
    if folder := re.search(_PLACEHOLDER_FOLDER, path):
        path = path[: folder.start()].removesuffix("/")
    return _ONE_WORD_PLACEHOLDER.fullmatch(path) is not None


def _absolute(path: str, user_home: Path) -> Path:
    if path == "~" or path.startswith("~/"):
        path = str(user_home) + path[1:]
    return Path(path).resolve()
