"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, which a home's settings run.

Reads the hook's JSON on stdin and finds, in the command, each ``git commit``, ``git push``,
other git command that writes a message, and ``gh`` or ``gh api`` post of text. Each runs the
matching script on the command's target, the repo it acts on, and a refusal blocks the call:
exit 2, with the script's findings on stderr for the agent. Any other command passes.

A hard stop fails closed: when the hook can't tell which command runs, its target or the text it
sends, and git or gh might run, it blocks. So a form it doesn't follow, such as ``git`` inside
``$(...)`` or behind ``xargs``, is blocked, not passed.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Union

SCRIPTS = Path(__file__).resolve().parent
BLOCK = 2

# A token of only these characters separates commands, such as ``&&``, ``|`` or ``);``.
SEPARATOR_CHARACTERS = set(";&|()\n")
REDIRECT = re.compile(r"\d*(?:<<<|[<>]+&?|&>>?)")
HEREDOC = re.compile(r"<<(-?)[ \t]*((?:'[^'\n]*'|\"[^\"\n]*\"|\\?[\w.-])+)")
# Words before a command that leave it the command to check: precommand modifiers and keywords.
PREFIXES = {
    "command", "exec", "time", "nohup", "builtin", "noglob", "nocorrect",
    "if", "then", "else", "elif", "while", "until", "do", "{", "!",
}
# Commands that may name git or gh in an argument without running it. Any other command whose
# arguments name git or gh, such as ``xargs``, ``eval`` or ``python3 -c``, is blocked.
NAMES_ONLY = {
    "echo", "printf", "which", "type", "man", "whence", "where", "grep", "rg", "ls", "cat",
    "head", "tail", "wc", "less", "brew",
}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "csh", "tcsh"}
# Variables a command or folder may name, which the hook reads from its own environment.
KNOWN_VARIABLES = re.compile(r"\$(?:\{(HOME|CLAUDE_PROJECT_DIR)\}|(HOME|CLAUDE_PROJECT_DIR)\b)")
STDIN_FILES = {"-", "/dev/stdin", "/dev/fd/0"}
# Text the shell would expand, so the text sent is not the word itself.
TEXT_EXPANDS = re.compile(r"\$\S|`")
MENTIONS_GIT = re.compile(r"(?<![\w.-])(?:git|gh)(?![\w.-])")

# Commands that change no file, index or text to post, so a check may follow them in one call.
READS = {"cd", "pushd", "true", "test", "[", "ls", "pwd", "}"} | NAMES_ONLY
GIT_READS = {"status", "diff", "log", "show", "rev-parse", "fetch"}
GH_READS = {"view", "list", "status", "checks", "diff"}
LEAK_CHECK_SCRIPT = re.compile(r"(?:^|/)leak-check/scripts/(?:staged|checkout|text)\.sh$")

GIT_VALUES = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
# git's own commands; any other is an alias, which the hook can't follow, or not a command.
GIT_COMMANDS = {
    "add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "cat-file",
    "check-ignore", "checkout", "cherry", "cherry-pick", "clean", "clone", "commit", "config",
    "describe", "diff", "difftool", "fetch", "format-patch", "fsck", "gc", "grep", "help", "init",
    "log", "ls-files", "ls-remote", "ls-tree", "merge", "merge-base", "mergetool", "mv", "notes",
    "pull", "push", "range-diff", "rebase", "reflog", "remote", "reset", "restore", "rev-list",
    "rev-parse", "revert", "rm", "send-pack", "shortlog", "show", "show-ref", "sparse-checkout",
    "stash", "status", "submodule", "switch", "symbolic-ref", "tag", "update-index", "version",
    "worktree",
}
GIT_PUSHES = {"push", "send-pack", "http-push"}
# Commands whose ``-m``/``-F`` message ends up in the repo's history.
GIT_MESSAGES = {"commit", "tag", "merge", "notes"}
# ``git commit``: options whose value is the next word, options that stage files, and the
# options whose value is message text or a message file.
COMMIT_VALUES = {
    "-m", "-F", "-C", "-c", "-t", "--message", "--file", "--reuse-message", "--reedit-message",
    "--template", "--author", "--date", "--fixup", "--squash", "--cleanup", "--trailer",
}
COMMIT_SHORT_STAGES = set("aio")
COMMIT_STAGES = {"--all", "--include", "--only", "--pathspec-from-file"}
MESSAGE_TEXTS = {"-m", "--message", "--trailer"}
MESSAGE_FILES = {"-F", "--file"}
MESSAGE_LONG = ("--message", "--file", "--trailer")

# Each ``gh`` post: its options whose value is text, and those whose value is a file of text.
_BODY = {"-b", "--body"}
_BODY_FILE = {"-F", "--body-file"}
_COMMENT = {"-c", "--comment"}
GH_POSTS: dict[tuple[str, str], tuple[set[str], set[str]]] = {
    ("issue", "create"): ({"-t", "--title"} | _BODY, _BODY_FILE),
    ("issue", "edit"): ({"-t", "--title"} | _BODY, _BODY_FILE),
    ("issue", "comment"): (_BODY, _BODY_FILE),
    ("issue", "close"): (_COMMENT, set()),
    ("issue", "reopen"): (_COMMENT, set()),
    ("pr", "create"): ({"-t", "--title"} | _BODY, _BODY_FILE),
    ("pr", "edit"): ({"-t", "--title"} | _BODY, _BODY_FILE),
    ("pr", "comment"): (_BODY, _BODY_FILE),
    ("pr", "review"): (_BODY, _BODY_FILE),
    ("pr", "merge"): ({"-t", "--subject"} | _BODY, _BODY_FILE),
    ("pr", "close"): (_COMMENT, set()),
    ("pr", "reopen"): (_COMMENT, set()),
    ("release", "create"): ({"-t", "--title", "-n", "--notes"}, {"-F", "--notes-file"}),
    ("release", "edit"): ({"-t", "--title", "-n", "--notes"}, {"-F", "--notes-file"}),
}
GH_URL = re.compile(r"(?:https?://)?github\.com/([\w.-]+/[\w.-]+)(?:[/#?]|$)")
GH_API_VALUES = {
    "-X", "--method", "-f", "--raw-field", "-F", "--field", "--input", "-H", "--header",
    "-q", "--jq", "-t", "--template", "--hostname", "-p", "--preview", "--cache",
}
GH_API_REPO = re.compile(r"(?:^|/)repos/([^/?#]+/[^/?#]+)(/[^?#]*)?")


class Blocked(Exception):
    """The command must not run; the message says why, for the agent."""


class Unknown:
    """A folder the hook can't tell, such as ``cd "$dir"``. Only a check that needs it blocks."""

    def __init__(self, word: str) -> None:
        self.word = word


Folder = Union[Path, Unknown]


@dataclass
class Command:
    """A simple command: its *words*, the variables assigned before it, whether it writes a file
    through a redirection or is part of a pipeline, and its stdin, as text or a file, when a
    redirection gives it. A subshell's ``(`` and ``)`` are commands of one word."""

    words: list[str]
    assigned: dict[str, str] = field(default_factory=dict)
    writes: bool = False
    piped: bool = False
    stdin_text: str | None = None
    stdin_file: str | None = None


@dataclass
class Check:
    """A script to run from *cwd*. The ``text`` script checks *files*, and each of *texts*
    written to a file of its own."""

    script: str
    cwd: Path
    args: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)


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
    try:
        script = Script(command)
    except ValueError as exc:
        if MENTIONS_GIT.search(re.sub(r"['\"\\]", "", command)):
            raise Blocked(f"can't parse the command ({exc}); simplify it and rerun") from exc
        return []
    if script.mentions_git:
        raise Blocked("the hook can't follow git or gh inside $(...) or backquotes; run it as its own command")
    checks: list[Check] = []
    changed = None
    outer: list[Folder] = []
    for each in script.commands:
        words = each.words
        found: list[Check] = []
        reads_only = True
        if words == ["("]:
            outer.append(cwd)
        elif words == [")"]:
            cwd = outer.pop() if outer else Unknown(")")
        elif words[0] in ("cd", "pushd"):
            target = _folder(words[1] if len(words) > 1 else "~", cwd)
            cwd = Unknown(" ".join(words)) if each.piped else target
        else:
            found, reads_only = _command_checks(each, cwd, script)
        if found and changed:
            raise Blocked(
                f"{changed!r} runs first in the same call and may change what the check must"
                " see, but the hook checks before the call runs; run it in its own call first,"
                " then rerun this command alone"
            )
        checks += found
        if not changed and (each.writes or not reads_only):
            changed = " ".join(words)[:60]
    return checks


def _command_checks(command: Command, cwd: Folder, script: Script) -> tuple[list[Check], bool]:
    """The checks *command* needs, and whether it changes no file, index or text to post."""
    words = command.words
    first = _expand_known(words[0])
    if script.unknown(first):
        raise Blocked(f"can't tell which command {words[0]!r} runs; write its name plainly")
    name = Path(first.removeprefix("=")).name
    if name in SHELLS:
        runs_check = len(words) > 1 and bool(LEAK_CHECK_SCRIPT.search(words[1]))
        return _shell(words, cwd, command), runs_check
    if name == "git" or name.startswith("git-"):
        subcommand = [name.removeprefix("git-")] if name != "git" else []
        return _git(subcommand + words[1:], cwd, command, script)
    if name == "gh":
        return _gh(words[1:], cwd, command, script)
    if name not in NAMES_ONLY and any(MENTIONS_GIT.search(word) for word in words[1:]):
        raise Blocked(f"the hook can't follow git or gh run through {name}; run it directly")
    return [], name in READS


def _shell(words: list[str], cwd: Folder, command: Command) -> list[Check]:
    """The checks for a shell run with ``-c <command>``, or with a here-document as its script.
    A script file it runs is not followed."""
    for index, word in enumerate(words[1:], 1):
        if re.fullmatch(r"-\w*c\w*", word) and index + 1 < len(words):
            return find_checks(words[index + 1], cwd)
    if command.stdin_text is not None:
        return find_checks(command.stdin_text, cwd)
    if any(MENTIONS_GIT.search(word) for word in words[1:]):
        raise Blocked(f"the hook can't follow git or gh run through {words[0]}; run it directly")
    return []


# Parsing the command


class Script:
    """A Bash tool command parsed into simple commands.

    Before splitting into words, each here-document's body is taken out, and each command or
    process substitution, ``$(...)``, backquotes, ``<(...)`` or ``>(...)``, is replaced by a
    placeholder word, so the shell's words are what is left. One form is read: a substitution
    ``$(cat <<'EOF' ... EOF)``, whose quoted delimiter stops any expansion, stands for its body.
    """

    def __init__(self, command: str) -> None:
        self._mark = f"@@{secrets.token_hex(4)}"
        self.bodies: list[str] = []
        self.expanding: set[int] = set()
        self.substitutions: list[str] = []
        text = self._scan(command)
        self.mentions_git = any(
            MENTIONS_GIT.search(re.sub(r"['\"\\]", "", s)) for s in self.substitutions
        )
        self.commands = self._split(text)

    def unknown(self, word: str) -> bool:
        """Whether *word* holds something the shell would expand, so the hook can't read it."""
        return bool(TEXT_EXPANDS.search(word)) or f"{self._mark}s" in word

    def text(self, value: str) -> str:
        """The text the shell sends for the word *value*; blocks when the hook can't read it."""
        if self.unknown(value):
            raise Blocked(
                "the text holds a $variable, $(command) or backquote the shell would expand,"
                " which the hook can't read; write it to a file and pass the file, or use a"
                " here-document with a quoted delimiter"
            )
        value = value.replace(f"{self._mark}d@@", "$").replace(f"{self._mark}q@@", "`")
        return re.sub(rf"{self._mark}b(\d+)@@", lambda m: self.bodies[int(m.group(1))], value)

    def body(self, word: str) -> str | None:
        """The here-document body a placeholder *word* stands for, or ``None``."""
        match = re.fullmatch(rf"{self._mark}h(\d+)@@", word)
        if match is None:
            return None
        number = int(match.group(1))
        if number in self.expanding and TEXT_EXPANDS.search(self.bodies[number]):
            raise Blocked(
                "the here-document's delimiter is not quoted, so the shell expands its text;"
                " quote the delimiter, as in <<'EOF'"
            )
        return self.bodies[number]

    def _scan(self, command: str) -> str:
        out: list[str] = []
        pending: list[tuple[int, str, bool]] = []
        quote = None
        index = 0
        while index < len(command):
            char, pair = command[index], command[index : index + 2]
            if quote == "'":
                quote = None if char == "'" else quote
                out.append(self._literal(char))
                index += 1
            elif pair == "\\\n":
                index += 2
            elif char == "\\":
                out.append(self._literal(pair[1:]) if pair[1:] in ("$", "`") else pair)
                index += 2
            elif pair in ("$(", "<(", ">(") or char == "`":
                if pair[0] in "<>" and quote:
                    out.append(char)
                    index += 1
                    continue
                end, word = self._substitution(command, index)
                out.append(word)
                index = end
            elif char == '"':
                quote = None if quote else '"'
                out.append(char)
                index += 1
            elif quote:
                out.append(char)
                index += 1
            elif char == "'":
                quote = "'"
                out.append(char)
                index += 1
            elif char == "#" and (index == 0 or command[index - 1] in " \t\n;&|()"):
                end = command.find("\n", index)
                index = len(command) if end < 0 else end
            elif command.startswith("<<<", index):
                out.append("<<<")
                index += 3
            elif match := HEREDOC.match(command, index):
                delimiter = match.group(2)
                plain = re.sub(r"['\"\\]", "", delimiter)
                number = len(self.bodies) + len(pending)
                pending.append((number, plain, match.group(1) == "-"))
                if plain == delimiter:
                    self.expanding.add(number)
                out.append(f"<< {self._mark}h{number}@@ ")
                index = match.end()
            elif char == "\n" and pending:
                out.append(char)
                index += 1
                for _, delimiter, strip_tabs in pending:
                    body, index = _read_body(command, index, delimiter, strip_tabs)
                    self.bodies.append(body)
                pending = []
            else:
                out.append(char)
                index += 1
        if quote:
            raise ValueError("no closing quotation")
        self.bodies += ["" for _ in pending]
        return "".join(out)

    def _literal(self, char: str) -> str:
        """*char* as the scan writes it in a quoted or escaped place: a ``$`` or backquote the
        shell sends as it is becomes a placeholder that ``text`` turns back."""
        return {"$": f"{self._mark}d@@", "`": f"{self._mark}q@@"}.get(char, char)

    def _substitution(self, command: str, start: int) -> tuple[int, str]:
        """The end of the substitution at *start*, and the placeholder word for it."""
        cat = re.compile(r"\$\(cat <<-?[ \t]*(['\"])([\w.-]+)\1[ \t]*\n")
        if match := cat.match(command, start):
            body, index = _read_body(command, match.end(), match.group(2), False)
            closing = re.compile(r"[ \t\n]*\)").match(command, index)
            if closing:
                self.bodies.append(body)
                return closing.end(), f"{self._mark}b{len(self.bodies) - 1}@@"
        if command[start] == "`":
            end = command.find("`", start + 1)
            if end < 0:
                raise ValueError("no closing backquote")
            end += 1
        else:
            end = _closing_paren(command, start + 2)
        self.substitutions.append(command[start:end])
        return end, f"{self._mark}s{len(self.substitutions) - 1}@@"

    def _split(self, text: str) -> list[Command]:
        lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        lexer.commenters = ""
        commands = [Command([])]
        redirect = None
        for token in lexer:
            if redirect is not None:
                self._redirect(commands[-1], redirect, token)
                redirect = None
            elif token and set(token) <= SEPARATOR_CHARACTERS:
                piped = "|" in token.replace("||", "")
                commands[-1].piped |= piped
                commands += [Command([c]) for c in token if c in "()"]
                commands.append(Command([], piped=piped))
            elif REDIRECT.fullmatch(token):
                redirect = token
            else:
                commands[-1].words.append(token)
        return [c for c in map(_without_prefixes, commands) if c.words]

    def _redirect(self, command: Command, operator: str, target: str) -> None:
        if ">" in operator:
            command.writes = True
        elif operator.endswith("<<<"):
            command.stdin_text, command.stdin_file = self.text(target) + "\n", None
        elif (body := self.body(target)) is not None:
            command.stdin_text, command.stdin_file = body, None
        elif operator.endswith("<"):
            command.stdin_text, command.stdin_file = None, target


def _read_body(command: str, index: int, delimiter: str, strip_tabs: bool) -> tuple[str, int]:
    """The here-document body from *index* to the line holding only *delimiter*, and the index
    after that line."""
    lines = []
    while index < len(command):
        end = command.find("\n", index)
        end = len(command) if end < 0 else end
        line, index = command[index:end], end + 1
        if (line.lstrip("\t") if strip_tabs else line) == delimiter:
            break
        lines.append(line + "\n")
    return "".join(lines), min(index, len(command))


def _closing_paren(command: str, index: int) -> int:
    """The index after the ``)`` that closes a ``(`` just before *index*, quotes followed."""
    depth = 1
    quote = None
    while index < len(command):
        char = command[index]
        if quote:
            if char == "\\" and quote == '"':
                index += 1
            elif char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == "\\":
            index += 1
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    raise ValueError("no closing parenthesis")


def _without_prefixes(command: Command) -> Command:
    """*command* without leading variable assignments and prefixes such as ``command -p``."""
    words = command.words
    while words:
        if re.fullmatch(r"\w+=.*", words[0], re.S):
            name, _, value = words.pop(0).partition("=")
            command.assigned[name] = value
        elif words[0] in PREFIXES:
            words.pop(0)
            while words and re.fullmatch(r"-[a-z]", words[0]):
                words.pop(0)
        else:
            break
    return command


def _expand_known(word: str) -> str:
    """*word* with ``$HOME`` and ``$CLAUDE_PROJECT_DIR`` expanded, when they are set."""
    return KNOWN_VARIABLES.sub(lambda m: os.environ.get(m.group(1) or m.group(2), "$"), word)


def _folder(word: str, cwd: Folder) -> Folder:
    """The folder *word* names, from *cwd*."""
    word = _expand_known(word)
    if re.search(r"[$`*?]|@@", word.removeprefix("~")) or word == "-":
        return Unknown(word)
    try:
        path = Path(word).expanduser()
    except RuntimeError:
        return Unknown(word)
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


def _options(words: list[str], valued: set[str]) -> list[tuple[str, str | None]]:
    """*words* as ``(option, value)`` pairs, for options in *valued* written as ``-x v``,
    ``-xv``, inside a cluster such as ``-am v``, or as ``--long=v``; any other word, and each
    flag of a cluster, has the value ``None``."""
    pairs: list[tuple[str, str | None]] = []
    rest = iter(words)
    for word in rest:
        if word.startswith("--") and "=" in word:
            option, _, value = word.partition("=")
            pairs.append((option, value))
        elif word in valued:
            pairs.append((word, next(rest, "")))
        elif re.fullmatch(r"-[^-].+", word):
            for position, letter in enumerate(word[1:], 2):
                if f"-{letter}" in valued:
                    pairs.append((f"-{letter}", word[position:] or next(rest, "")))
                    break
                pairs.append((f"-{letter}", None))
        else:
            pairs.append((word, None))
    return pairs


def _read_from(name: str, command: Command, cwd: Folder) -> tuple[list[str], list[str]]:
    """The texts and files to check for the file *name*; ``-`` or ``/dev/stdin`` is stdin."""
    if name not in STDIN_FILES:
        return [], [str(_known(_folder(name, cwd)))]
    if command.stdin_text is not None:
        return [command.stdin_text], []
    if command.stdin_file is not None:
        return [], [str(_known(_folder(command.stdin_file, cwd)))]
    raise Blocked(
        "the text comes from stdin, which the hook can't read; write it to a file and pass the"
        " file, or use a here-document"
    )


def _checkout_check(cwd: Folder) -> Check:
    return Check("checkout", _known(cwd), [str(_known(cwd))])


# git


def _git(
    words: list[str], cwd: Folder, command: Command, script: Script
) -> tuple[list[Check], bool]:
    index = 0
    while index < len(words) and words[index].startswith("-"):
        word = words[index]
        option, equals, value = word.partition("=") if word.startswith("--") else (word, "", "")
        if option in GIT_VALUES and not equals:
            value = words[index + 1] if index + 1 < len(words) else ""
            index += 1
        index += 1
        if option == "-C":
            cwd = _folder(value, cwd)
        elif option in ("--git-dir", "--work-tree", "--exec-path"):
            cwd = Unknown(f"{option}={value}")
        elif option == "--config-env" or (option == "-c" and re.match(r"(alias|include)", value, re.I)):
            raise Blocked("the hook can't follow git config set on the command line; drop it")
    if any(name.startswith("GIT_") for name in command.assigned) or any(
        name in os.environ for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
    ):
        cwd = Unknown("GIT_* variables")
    subcommand, rest = (words[index], words[index + 1 :]) if index < len(words) else ("", [])
    if subcommand and subcommand not in GIT_COMMANDS:
        if isinstance(cwd, Unknown) or _git_alias(subcommand, cwd):
            raise Blocked(
                f"git {subcommand} may be an alias, which the hook can't follow; run the git"
                " command it stands for"
            )
    if subcommand in GIT_PUSHES:
        if any(word.startswith(("--repo", "--receive-pack", "--exec")) for word in rest):
            raise Blocked("the hook checks a push to a named remote only; add the remote, then push to it")
        positional = [word for word, value in _options(rest, {"-o", "--push-option"}) if value is None and not word.startswith("-")]
        if positional and re.search(r"://|^[\w.-]+@|^[/.~]", positional[0]):
            raise Blocked("the hook checks a push to a named remote only; add the remote, then push to it")
        return [_checkout_check(cwd)], True
    if subcommand in GIT_MESSAGES:
        return _message_checks(subcommand, rest, cwd, command, script), True
    return [], subcommand in GIT_READS


def _git_alias(subcommand: str, cwd: Path) -> bool:
    folder = cwd if cwd.is_dir() else None
    cmd = ["git", "config", "--get", f"alias.{subcommand}"]
    return subprocess.run(cmd, cwd=folder, capture_output=True).returncode == 0


def _message_checks(
    subcommand: str, words: list[str], cwd: Folder, command: Command, script: Script
) -> list[Check]:
    """The checks for a git command that writes a message: its ``-m``, ``-F`` and ``--trailer``
    text; and for ``commit``, the index and, with ``-a``, ``-i``, ``-o`` or paths, the working
    tree it also takes files from."""
    checks = [Check("staged", _known(cwd))] if subcommand == "commit" else []
    stages = False
    texts: list[str] = []
    files: list[str] = []
    words = [_long_option(word) for word in words]
    for index, (option, value) in enumerate(_options(words, COMMIT_VALUES)):
        if option == "--":
            stages |= index + 1 < len(words)
            break
        if value is None:
            stages |= option in COMMIT_STAGES or option.startswith("--pathspec-from-file")
            stages |= option[1:] in COMMIT_SHORT_STAGES or not option.startswith("-")
        elif option in MESSAGE_TEXTS:
            texts.append(script.text(value))
        elif option in MESSAGE_FILES:
            read_texts, read_files = _read_from(value, command, cwd)
            texts += read_texts
            files += read_files
    if stages and subcommand == "commit":
        checks.append(_checkout_check(cwd))
    if texts or files:
        checks.append(Check("text", _known(cwd), [], files, texts))
    return checks


def _long_option(word: str) -> str:
    """*word* with an abbreviated message option, such as ``--mess``, spelled out, as git
    accepts it."""
    option, equals, value = word.partition("=")
    if len(option) > 3 and option.startswith("--"):
        option = next((o for o in MESSAGE_LONG if o.startswith(option)), option)
    return option + equals + value


# gh


def _gh(
    words: list[str], cwd: Folder, command: Command, script: Script
) -> tuple[list[Check], bool]:
    if words[:1] == ["api"]:
        return _gh_api(words[1:], cwd, command, script), False
    positional = [w for w, v in _options(words, {"-R", "--repo"}) if v is None and not w.startswith("-")]
    post = tuple(positional[:2])
    if post == ("repo", "create"):
        return _gh_repo_create(words, cwd), False
    if post not in GH_POSTS:
        return [], len(positional) > 1 and positional[1] in GH_READS
    text_options, file_options = GH_POSTS[post]  # type: ignore[index]
    pairs = _options(words, text_options | file_options | {"-R", "--repo"})
    texts = [script.text(v) for o, v in pairs if o in text_options and v is not None]
    files: list[str] = []
    for option, value in pairs:
        if option in file_options and value is not None:
            read_texts, read_files = _read_from(value, command, cwd)
            texts += read_texts
            files += read_files
    return [_text_check(_gh_repo(pairs, command), cwd, texts, files)], True


def _gh_repo(pairs: list[tuple[str, str | None]], command: Command) -> str | None:
    """The repo ``gh`` posts to as ``owner/repo``: its ``-R`` option, a GitHub URL argument,
    or ``GH_REPO``; or else ``None`` for the repo of its folder."""
    repo = next((value for option, value in pairs if option in ("-R", "--repo")), None)
    urls = (GH_URL.match(option) for option, value in pairs if value is None)
    repo = repo or next((url.group(1) for url in urls if url), None)
    repo = repo or command.assigned.get("GH_REPO") or os.environ.get("GH_REPO")
    if repo is None:
        return None
    return re.sub(r"^(?:https?://)?github\.com/", "", repo).removesuffix(".git")


def _gh_repo_create(words: list[str], cwd: Folder) -> list[Check]:
    """``gh repo create --push`` pushes the ``--source`` checkout, so it gets the push check."""
    pairs = _options(words, {"-s", "--source"})
    if not any(option == "--push" for option, value in pairs):
        return []
    source = next((value for option, value in pairs if option in ("-s", "--source")), ".")
    return [_checkout_check(_folder(source or ".", cwd))]


def _gh_api(words: list[str], cwd: Folder, command: Command, script: Script) -> list[Check]:
    """The text check for a ``gh api`` write."""
    pairs = _options(words, GH_API_VALUES)
    endpoint = next((option for option, value in pairs if value is None), "")
    method = next((v.upper() for o, v in pairs if o in ("-X", "--method") and v), None)
    texts: list[str] = []
    files: list[str] = []
    for option, value in pairs:
        if value is None:
            continue
        typed = value.partition("=")[2]
        source = None
        if option in ("-F", "--field") and typed.startswith("@"):
            source = typed[1:]
        elif option in ("-f", "--raw-field", "-F", "--field"):
            texts.append(script.text(value))
        elif option == "--input":
            source = value
        if source is not None:
            read_texts, read_files = _read_from(source, command, cwd)
            texts += read_texts
            files += read_files
    if method == "GET" or (method is None and not texts and not files):
        return []
    if endpoint == "graphql":
        if not any("mutation" in text for text in texts) and not files:
            return []
        raise Blocked(
            "the hook can't tell which repo a GraphQL mutation posts to; use gh issue or gh pr,"
            " or the REST endpoint under repos/<owner>/<repo>/"
        )
    match = GH_API_REPO.search(endpoint)
    if match is None:
        raise Blocked(f"the hook can't tell which repo the gh api write to {endpoint!r} posts to")
    if re.match(r"/(?:contents|git)/", match.group(2) or ""):
        raise Blocked("the hook can't check file contents sent through gh api; commit and push with git")
    repo = None if "{" in match.group(1) else match.group(1)
    return [_text_check(repo or _gh_repo([], command), cwd, texts, files)]


def _text_check(repo: str | None, cwd: Folder, texts: list[str], files: list[str]) -> Check:
    """The ``text`` check for a post to *repo*, or else to the repo of the checkout at *cwd*."""
    if repo is not None:
        return Check("text", Path.cwd(), ["--repo", repo], files, texts)
    return Check("text", _known(cwd), [], files, texts)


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
        for number, text in enumerate(check.texts):
            file = Path(folder) / f"text{number}.txt"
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
