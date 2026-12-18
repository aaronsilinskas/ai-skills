"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, which a home's settings run.

Reads the hook's JSON on stdin and finds, in the command, each ``git commit``, ``git push`` and
``gh`` post of issue, PR or comment text. Each runs the matching script on the command's target,
the repo it acts on, and a refusal blocks the call: exit 2, with the script's findings on stderr
for the agent. Any other command passes. When the hook can't tell a target, or fails, it blocks
too: a hard stop fails closed.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BLOCK = 2
SEPARATORS = {"&&", "||", ";", ";;", "|", "|&", "&", "(", ")", "\n"}
REDIRECT = re.compile(r"[<>]+&?|&>>?")
PREFIXES = {"env", "command", "exec", "time", "nohup", "builtin"}
SHELLS = {"sh", "bash", "zsh", "dash"}
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([\w.-]+)\1")
# A word the shell would expand, so its folder or file is not the word itself.
EXPANDS = re.compile(r"[$`*?]")
# Commands that change no file, index or text to post, so a check may follow them in one call.
READS = {"cd", "pushd", "true", "test", "[", "ls", "pwd"}
GIT_READS = {"status", "diff", "log", "show", "rev-parse", "fetch"}
GH_READS = {"view", "list", "status", "checks", "diff"}
LEAK_CHECK_SCRIPT = re.compile(r"(?:^|/)leak-check/scripts/(?:staged|checkout|text)\.sh$")
GIT_VALUES = {"-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
# ``git commit``: options whose value is the next word, and options that stage files.
COMMIT_VALUES = {
    "--message", "--file", "--reuse-message", "--reedit-message", "--template", "--author",
    "--date", "--fixup", "--squash", "--cleanup", "--trailer",
}
COMMIT_SHORT_VALUES = set("mFCct")
COMMIT_STAGES = {"--all", "--include", "--only", "--pathspec-from-file"}
COMMIT_SHORT_STAGES = set("aio")
GH_POSTS = {
    ("issue", "create"), ("issue", "edit"), ("issue", "comment"),
    ("pr", "create"), ("pr", "edit"), ("pr", "comment"), ("pr", "review"),
}
GH_TEXTS = {"-t", "--title", "-b", "--body"}
GH_FILES = {"-F", "--body-file"}
GH_API_ENDPOINT = re.compile(r"/?repos/([^/]+/[^/]+)/(?:issues|pulls)(?:/|$)")


class Blocked(Exception):
    """The command must not run; the message says why, for the agent."""


class Unknown:
    """A folder the hook can't tell, such as ``cd "$dir"``. Only a check that needs it blocks."""

    def __init__(self, word: str) -> None:
        self.word = word


Folder = Path | Unknown


@dataclass
class Check:
    """A script to run from *cwd*. The ``text`` script checks *files*, and each of *texts*
    written to a file named after its key."""

    script: str
    cwd: Path
    args: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    texts: dict[str, str] = field(default_factory=dict)


def main() -> int:
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
        for check in find_checks(command, Path(data.get("cwd") or os.getcwd())):
            run(check)
    except Blocked as blocked:
        print(f"leak-check hook: blocked: {blocked}", file=sys.stderr)
        return BLOCK
    except Exception as exc:  # noqa: BLE001 - a hard stop fails closed
        print(f"leak-check hook: blocked, since the hook failed: {exc!r}", file=sys.stderr)
        return BLOCK
    return 0


def find_checks(command: str, cwd: Folder) -> list[Check]:
    """The checks *command*, run from *cwd*, needs before it may run."""
    command, heredocs = _strip_heredocs(command)
    try:
        tokens = _tokens(command)
    except ValueError as exc:
        if re.search(r"\b(git|gh)\b", command):
            raise Blocked(f"can't parse the command ({exc}); simplify it and rerun") from exc
        return []
    checks: list[Check] = []
    changed = None
    for words, writes in _commands(tokens):
        name = Path(words[0]).name
        found: list[Check] = []
        if name in ("cd", "pushd"):
            cwd = _folder(words[1] if len(words) > 1 else "~", cwd)
        elif name in SHELLS and len(words) > 2 and re.fullmatch(r"-\w*c\w*", words[1]):
            found = find_checks(words[2], cwd)
        elif name == "git":
            found = _git(words[1:], cwd)
        elif name == "gh":
            found = _gh(words[1:], cwd, heredocs)
        if found and changed:
            raise Blocked(
                f"{changed!r} runs first in the same call and may change what the check must"
                " see, but the hook checks before the call runs; run it in its own call first,"
                " then rerun this command alone"
            )
        checks += found
        if not changed and (writes or not (found or _reads_only(words))):
            changed = " ".join(words)[:60]
    return checks


def _reads_only(words: list[str]) -> bool:
    """Whether the command *words* leaves the files, the index and text to post as they were."""
    name = Path(words[0]).name
    if name in SHELLS:
        return len(words) > 1 and bool(LEAK_CHECK_SCRIPT.search(words[1]))
    if name == "git":
        return _git_split(words[1:], Path.cwd())[1] in GIT_READS
    if name == "gh":
        rest = _gh_repo(words[1:])[1]
        return len(rest) > 1 and rest[1] in GH_READS
    return name in READS


def _strip_heredocs(command: str) -> tuple[str, list[str]]:
    """*command* without its here-documents' bodies, and the bodies."""
    lines = command.split("\n")
    kept: list[str] = []
    bodies: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        for match in HEREDOC.finditer(line):
            start = index
            while index < len(lines) and lines[index].strip() != match.group(2):
                index += 1
            bodies.append("\n".join(lines[start:index]) + "\n")
            index += 1
    return "\n".join(kept), bodies


def _tokens(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def _commands(tokens: list[str]) -> list[tuple[list[str], bool]]:
    """The simple commands in *tokens*, without redirections, comments, leading variable
    assignments or prefix commands such as ``env``; each with whether it writes to a file
    through a redirection."""
    commands: list[tuple[list[str], bool]] = [([], False)]
    redirected = False
    for token in tokens:
        if token in SEPARATORS:
            commands.append(([], False))
        elif redirected:
            redirected = False
        elif REDIRECT.fullmatch(token):
            redirected = True
            if ">" in token:
                commands[-1] = (commands[-1][0], True)
        else:
            commands[-1][0].append(token)
    unwrapped = []
    for words, writes in commands:
        while words and (re.fullmatch(r"\w+=.*", words[0], re.S) or words[0] in PREFIXES):
            words = words[1:]
        if words and not words[0].startswith("#"):
            unwrapped.append((words, writes))
    return unwrapped


def _folder(word: str, cwd: Folder) -> Folder:
    """The folder *word* names, from *cwd*."""
    if EXPANDS.search(word.removeprefix("~")) or word == "-":
        return Unknown(word)
    path = Path(word).expanduser()
    if path.is_absolute():
        return path
    return cwd if isinstance(cwd, Unknown) else cwd / path


def _known(folder: Folder) -> Path:
    if isinstance(folder, Unknown):
        raise Blocked(
            f"can't tell which repo the command acts on, since {folder.word!r} is not a literal"
            " folder; use a literal path and rerun"
        )
    return folder


# git


def _git_split(words: list[str], cwd: Folder) -> tuple[Folder, str, list[str]]:
    """The folder ``git`` with *words*, run from *cwd*, acts on, its subcommand and the words
    after it."""
    index = 0
    while index < len(words) and words[index].startswith("-"):
        if words[index] == "-C" and index + 1 < len(words):
            cwd = _folder(words[index + 1], cwd)
            index += 1
        elif words[index] in GIT_VALUES:
            index += 1
        index += 1
    if index >= len(words):
        return cwd, "", []
    return cwd, words[index], words[index + 1 :]


def _git(words: list[str], cwd: Folder) -> list[Check]:
    cwd, subcommand, rest = _git_split(words, cwd)
    if subcommand == "push":
        return [Check("checkout", _known(cwd), [str(_known(cwd))])]
    if subcommand != "commit":
        return []
    checks = [Check("staged", _known(cwd))]
    if _commit_stages_files(rest):
        checks.append(Check("checkout", _known(cwd), [str(_known(cwd))]))
    return checks


def _commit_stages_files(words: list[str]) -> bool:
    """Whether ``git commit`` with *words* also commits files from the working tree: ``-a``,
    ``-i``, ``-o`` or paths."""
    index = 0
    while index < len(words):
        word = words[index]
        index += 1
        if word == "--":
            return index < len(words)
        if word.startswith("--"):
            if word.partition("=")[0] in COMMIT_STAGES:
                return True
            index += word in COMMIT_VALUES
        elif word.startswith("-") and len(word) > 1:
            for position, letter in enumerate(word[1:], 2):
                if letter in COMMIT_SHORT_STAGES:
                    return True
                if letter in COMMIT_SHORT_VALUES:
                    index += position == len(word)
                    break
        else:
            return True
    return False


# gh


def _gh(words: list[str], cwd: Folder, heredocs: list[str]) -> list[Check]:
    repo, words = _gh_repo(words)
    if words[:1] == ["api"]:
        return _gh_api(words[1:], cwd, heredocs)
    if tuple(words[:2]) not in GH_POSTS:
        return []
    texts: list[str] = []
    files: list[str] = []
    options = iter(words[2:])
    for word in options:
        option, equals, value = word.partition("=")
        if option in GH_TEXTS | GH_FILES and not equals:
            value = next(options, "")
        if option in GH_TEXTS:
            texts.append(value)
        elif option in GH_FILES:
            files.append(value)
    return [_text_check(repo, cwd, texts, files, heredocs)]


def _gh_repo(words: list[str]) -> tuple[str | None, list[str]]:
    """The ``-R``/``--repo`` value in *words* as ``owner/repo``, and the other words."""
    repo = None
    rest: list[str] = []
    options = iter(words)
    for word in options:
        if word in ("-R", "--repo"):
            repo = next(options, "")
        elif word.startswith("--repo="):
            repo = word.removeprefix("--repo=")
        else:
            rest.append(word)
    if repo is not None:
        repo = re.sub(r"^(?:https?://)?github\.com/", "", repo).removesuffix(".git")
    return repo, rest


def _gh_api(words: list[str], cwd: Folder, heredocs: list[str]) -> list[Check]:
    """The text check for ``gh api`` writing to an issue or pull request endpoint."""
    match = next(filter(None, map(GH_API_ENDPOINT.match, words)), None)
    if match is None:
        return []
    method = None
    texts: list[str] = []
    files: list[str] = []
    for option, value in zip(words, words[1:]):
        if option in ("-X", "--method"):
            method = value.upper()
        elif option in ("-f", "--raw-field"):
            texts.append(value)
        elif option in ("-F", "--field"):
            typed = value.partition("=")[2]
            if typed.startswith("@"):
                files.append(typed[1:])
            else:
                texts.append(value)
        elif option == "--input":
            files.append(value)
    if method in (None, "GET") and not texts and not files:
        return []
    repo = None if "{" in match.group(1) else match.group(1)
    return [_text_check(repo, cwd, texts, files, heredocs)]


def _text_check(
    repo: str | None, cwd: Folder, texts: list[str], files: list[str], heredocs: list[str]
) -> Check:
    """The ``text`` check for a post to *repo*, or else to the repo of the checkout at *cwd*."""
    paths = []
    for name in files:
        if name != "-":
            paths.append(str(_known(_folder(name, cwd))))
        elif heredocs:
            texts += heredocs
        else:
            raise Blocked(
                "the text comes from stdin, which the hook can't read; write it to a file and"
                " pass that, such as --body-file <file>"
            )
    named = {f"text{n}": text for n, text in enumerate(texts)}
    if repo is not None:
        return Check("text", Path.cwd(), ["--repo", repo], paths, named)
    return Check("text", _known(cwd), [], paths, named)


def run(check: Check) -> None:
    """Runs *check*'s script; raises ``Blocked`` with its findings when it refuses."""
    if check.script == "text" and not check.files and not check.texts:
        return
    if not check.cwd.is_dir():
        raise Blocked(f"{check.cwd} is not a folder, so the hook can't tell the target repo")
    env = dict(os.environ)
    if not env.get("LEAK_CHECK_HOME") and env.get("CLAUDE_PROJECT_DIR"):
        env["LEAK_CHECK_HOME"] = env["CLAUDE_PROJECT_DIR"]
    with tempfile.TemporaryDirectory() as folder:
        files = list(check.files)
        for name, text in check.texts.items():
            file = Path(folder) / f"{name}.txt"
            file.write_text(text)
            files.append(str(file))
        result = subprocess.run(
            ["sh", str(SCRIPTS / f"{check.script}.sh"), *check.args, *files],
            cwd=check.cwd,
            env=env,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
    if result.returncode != 0:
        raise Blocked(f"the leak check's {check.script} script refused:\n{result.stderr.strip()}")


if __name__ == "__main__":
    sys.exit(main())
