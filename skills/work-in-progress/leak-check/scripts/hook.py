"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, which a home's settings run.

Reads the hook's JSON on stdin and finds, in the command, each ``git commit``, ``git push`` and
``gh`` or ``gh api`` post of text. Each runs the matching script on the command's target, the
repo it acts on, and a refusal blocks the call: exit 2, with the script's findings on stderr for
the agent. Any other command passes. When the hook can't tell a target or the text sent, or
fails, it blocks too: a hard stop fails closed.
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
from typing import Union

SCRIPTS = Path(__file__).resolve().parent
BLOCK = 2

# A token of only these characters separates commands, such as ``&&``, ``|`` or ``);``.
SEPARATOR_CHARACTERS = set(";&|()\n")
REDIRECT = re.compile(r"\d*(?:[<>]+&?|&>>?)")
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([\w.-]+)\2")
HEREDOC_WORD = "__leak_check_heredoc_"
# Words before a command that leave it the command to check, shell keywords included.
PREFIXES = {
    "command", "exec", "time", "nohup", "builtin",
    "if", "then", "else", "elif", "while", "until", "do", "{", "!",
}
# Commands that run another command the hook can't follow.
WRAPPERS = {"sudo", "doas", "eval", "xargs", "nice", "timeout", "watch", "parallel", "find", "env"}
SHELLS = {"sh", "bash", "zsh", "dash"}
# A word the shell would expand, so the folder or file it names is not the word itself.
EXPANDS = re.compile(r"[$`*?]")
# Text the shell would expand, so the text sent is not the word itself; and the one such form
# the hook reads: ``"$(cat <<'EOF' ... EOF)"``, whose quoted delimiter stops any expansion.
TEXT_EXPANDS = re.compile(r"\$[\w{(@*#?!$-]|`")
CAT_HEREDOC = re.compile(r"\$\(cat <<-?[ \t]*(['\"])([\w.-]+)\1[ \t]*\n(.*\n)?[ \t]*\2[ \t]*\n?\)", re.S)

# Commands that change no file, index or text to post, so a check may follow them in one call.
READS = {"cd", "pushd", "true", "test", "[", "ls", "pwd", "}"}
GIT_READS = {"status", "diff", "log", "show", "rev-parse", "fetch"}
GH_READS = {"view", "list", "status", "checks", "diff"}
LEAK_CHECK_SCRIPT = re.compile(r"(?:^|/)leak-check/scripts/(?:staged|checkout|text)\.sh$")

GIT_VALUES = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
# Variables and options that pick the repo git acts on, in place of its folder.
GIT_TARGETS = ("GIT_DIR", "GIT_WORK_TREE")
# git's own commands; any other is an alias, which the hook can't follow, or not a command.
GIT_COMMANDS = {
    "add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "cat-file",
    "check-ignore", "checkout", "cherry", "cherry-pick", "clean", "clone", "commit", "config",
    "describe", "diff", "difftool", "fetch", "format-patch", "fsck", "gc", "grep", "help", "init",
    "log", "ls-files", "ls-remote", "ls-tree", "merge", "merge-base", "mergetool", "mv", "notes",
    "pull", "push", "range-diff", "rebase", "reflog", "remote", "reset", "restore", "rev-list",
    "rev-parse", "revert", "rm", "shortlog", "show", "show-ref", "sparse-checkout", "stash",
    "status", "submodule", "switch", "symbolic-ref", "tag", "update-index", "version",
    "worktree",
}
# ``git commit``: options whose value is the next word, options that stage files, and the
# options that give the message.
COMMIT_VALUES = {
    "-m", "-F", "-C", "-c", "-t", "--message", "--file", "--reuse-message", "--reedit-message",
    "--template", "--author", "--date", "--fixup", "--squash", "--cleanup", "--trailer",
}
COMMIT_SHORT_STAGES = set("aio")
COMMIT_STAGES = {"--all", "--include", "--only", "--pathspec-from-file"}
COMMIT_MESSAGES = {"-m", "--message"}
COMMIT_MESSAGE_FILES = {"-F", "--file"}

GH_POSTS = {
    ("issue", "create"), ("issue", "edit"), ("issue", "comment"),
    ("pr", "create"), ("pr", "edit"), ("pr", "comment"), ("pr", "review"), ("pr", "merge"),
    ("release", "create"), ("release", "edit"),
}
GH_TEXTS = {"-t", "--title", "-b", "--body", "--subject", "-n", "--notes"}
GH_FILES = {"-F", "--body-file", "--notes-file"}
GH_VALUES = GH_TEXTS | GH_FILES | {"-R", "--repo"}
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
    through a redirection, and its stdin: a here-document's text, a file, or ``"pipe"``. A
    subshell's ``(`` and ``)`` are commands of one word."""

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
        commands = _commands(command)
    except ValueError as exc:
        if re.search(r"\b(git|gh)\b", command):
            raise Blocked(f"can't parse the command ({exc}); simplify it and rerun") from exc
        return []
    checks: list[Check] = []
    changed = None
    outer: list[Folder] = []
    for each in commands:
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
            found, reads_only = _command_checks(each, cwd)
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


def _command_checks(command: Command, cwd: Folder) -> tuple[list[Check], bool]:
    """The checks *command* needs, and whether it changes no file, index or text to post."""
    words = command.words
    name = Path(words[0]).name
    if name in SHELLS:
        if len(words) > 2 and re.fullmatch(r"-\w*c\w*", words[1]):
            return find_checks(words[2], cwd), False
        return [], len(words) > 1 and bool(LEAK_CHECK_SCRIPT.search(words[1]))
    if name == "git":
        return _git(words[1:], cwd, command)
    if name == "gh":
        return _gh(words[1:], cwd, command)
    if name in WRAPPERS and any(re.search(r"\b(git|gh)\b", word) for word in words[1:]):
        raise Blocked(f"the hook can't follow git or gh run through {name}; run it directly")
    return [], name in READS


# Parsing the command


def _commands(command: str) -> list[Command]:
    """The simple commands in *command*, without comments, redirections, variable assignments
    or prefixes such as ``command``."""
    text, bodies = _here_documents(command)
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    commands = [Command([])]
    redirect = None
    for token in lexer:
        if redirect is not None:
            _redirect(commands[-1], redirect, token, bodies)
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
    simple = []
    for each in commands:
        while each.words and (re.fullmatch(r"\w+=.*", each.words[0], re.S) or each.words[0] in PREFIXES):
            name, equals, value = each.words.pop(0).partition("=")
            if equals:
                each.assigned[name] = value
        if each.words:
            simple.append(each)
    return simple


def _redirect(command: Command, operator: str, target: str, bodies: list[str]) -> None:
    if ">" in operator:
        command.writes = True
    elif target.startswith(HEREDOC_WORD):
        command.stdin_text = bodies[int(target.removeprefix(HEREDOC_WORD))]
    elif operator.endswith("<"):
        command.stdin_file = target


def _here_documents(command: str) -> tuple[str, list[str]]:
    """*command* with each here-document's body taken out and its delimiter replaced by a
    numbered word, and the bodies, in order. Quotes and comments are followed, so ``<<`` in
    them starts nothing, and a line continuation joins its lines."""
    out: list[str] = []
    bodies: list[str] = []
    pending: list[tuple[str, bool]] = []
    quote = None
    index = 0
    while index < len(command):
        char = command[index]
        pair = command[index : index + 2]
        if quote:
            if pair == "\\\n" and quote == '"':
                index += 2
                continue
            if char == "\\" and quote == '"':
                out.append(pair)
                index += 2
                continue
            quote = None if char == quote else quote
            out.append(char)
            index += 1
        elif pair == "\\\n":
            index += 2
        elif char == "\\":
            out.append(pair)
            index += 2
        elif char in "'\"":
            quote = char
            out.append(char)
            index += 1
        elif char == "#" and (index == 0 or command[index - 1] in " \t\n;&|()"):
            end = command.find("\n", index)
            index = len(command) if end < 0 else end
        elif (match := HEREDOC.match(command, index)) and command[index : index + 3] != "<<<":
            out.append(f"<< {HEREDOC_WORD}{len(bodies) + len(pending)} ")
            pending.append((match.group(3), match.group(1) == "-"))
            index = match.end()
        elif char == "\n" and pending:
            out.append(char)
            index += 1
            for delimiter, strip_tabs in pending:
                lines = []
                while index < len(command):
                    end = command.find("\n", index)
                    end = len(command) if end < 0 else end
                    line, index = command[index:end], end + 1
                    if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                        break
                    lines.append(line + "\n")
                bodies.append("".join(lines))
            pending = []
        else:
            out.append(char)
            index += 1
    if quote:
        raise ValueError("no closing quotation")
    bodies += ["" for _ in pending]
    return "".join(out), bodies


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


def _options(words: list[str], valued: set[str]) -> list[tuple[str, str | None]]:
    """*words* as ``(option, value)`` pairs, for options in *valued* written as ``-x v``,
    ``-xv`` or ``--long=v``; any other word has the value ``None``."""
    pairs: list[tuple[str, str | None]] = []
    rest = iter(words)
    for word in rest:
        if word.startswith("--") and "=" in word:
            option, _, value = word.partition("=")
            pairs.append((option, value))
        elif word in valued:
            pairs.append((word, next(rest, "")))
        elif not word.startswith("--") and word[:2] in valued and len(word) > 2:
            pairs.append((word[:2], word[2:]))
        else:
            pairs.append((word, None))
    return pairs


def _text(value: str) -> str:
    """The text the shell sends for the word *value*; blocks when it would expand."""
    if match := CAT_HEREDOC.fullmatch(value):
        return match.group(3) or ""
    if TEXT_EXPANDS.search(value):
        raise Blocked(
            "the text holds a $variable, $(command) or backquote the shell would expand, which"
            " the hook can't read; write it to a file and pass the file, or use a here-document"
            " with a quoted delimiter"
        )
    return value


def _read_from(name: str, command: Command, cwd: Folder) -> tuple[list[str], list[str]]:
    """The texts and files to check for the file *name*, ``-`` for *command*'s stdin."""
    if name != "-":
        return [], [str(_known(_folder(name, cwd)))]
    if command.stdin_text is not None:
        return [command.stdin_text], []
    if command.stdin_file is not None:
        return [], [str(_known(_folder(command.stdin_file, cwd)))]
    raise Blocked(
        "the text comes from stdin, which the hook can't read; write it to a file and pass the"
        " file, or use a here-document"
    )


# git


def _git(words: list[str], cwd: Folder, command: Command) -> tuple[list[Check], bool]:
    index = 0
    while index < len(words) and words[index].startswith("-"):
        option, equals, value = words[index].partition("=") if words[index].startswith("--") else (words[index], "", "")
        if option in GIT_VALUES and not equals:
            value = words[index + 1] if index + 1 < len(words) else ""
            index += 1
        index += 1
        if option == "-C":
            cwd = _folder(value, cwd)
        elif option in ("--git-dir", "--work-tree"):
            cwd = Unknown(f"{option}={value}")
        elif option == "-c" and value.lower().startswith("alias."):
            raise Blocked("the hook can't follow a git alias; run the git command it stands for")
    if target := next((v for v in GIT_TARGETS if v in command.assigned or v in os.environ), None):
        cwd = Unknown(f"${target}")
    subcommand, rest = (words[index], words[index + 1 :]) if index < len(words) else ("", [])
    if subcommand and subcommand not in GIT_COMMANDS and _git_alias(subcommand, cwd):
        raise Blocked(
            f"git {subcommand} is an alias, which the hook can't follow; run the git command it"
            " stands for"
        )
    if subcommand == "push":
        return [_checkout_check(cwd)], True
    if subcommand == "commit":
        return _commit(rest, cwd, command), True
    return [], subcommand in GIT_READS


def _git_alias(subcommand: str, cwd: Folder) -> bool:
    folder = None if isinstance(cwd, Unknown) or not cwd.is_dir() else cwd
    cmd = ["git", "config", "--get", f"alias.{subcommand}"]
    return subprocess.run(cmd, cwd=folder, capture_output=True).returncode == 0


def _checkout_check(cwd: Folder) -> Check:
    return Check("checkout", _known(cwd), [str(_known(cwd))])


def _commit(words: list[str], cwd: Folder, command: Command) -> list[Check]:
    """The checks for ``git commit`` with *words*: the index; with ``-a``, ``-i``, ``-o`` or
    paths, the working tree it also takes files from; and the message."""
    checks = [Check("staged", _known(cwd))]
    stages = False
    texts: list[str] = []
    files: list[str] = []
    pairs = _options(words, COMMIT_VALUES)
    for index, (option, value) in enumerate(pairs):
        if option == "--":
            stages |= index + 1 < len(pairs)
            break
        if value is None:
            short = option.startswith("-") and not option.startswith("--")
            stages |= option in COMMIT_STAGES or (short and bool(set(option) & COMMIT_SHORT_STAGES))
            stages |= not option.startswith("-")
            stages |= option.startswith("--pathspec-from-file")
        elif option in COMMIT_MESSAGES:
            texts.append(_text(value))
        elif option in COMMIT_MESSAGE_FILES:
            read_texts, read_files = _read_from(value, command, cwd)
            texts += read_texts
            files += read_files
    if stages:
        checks.append(_checkout_check(cwd))
    if texts or files:
        checks.append(Check("text", _known(cwd), [], files, texts))
    return checks


# gh


def _gh(words: list[str], cwd: Folder, command: Command) -> tuple[list[Check], bool]:
    if words[:1] == ["api"]:
        return _gh_api(words[1:], cwd, command), False
    pairs = _options(words, GH_VALUES)
    positional = tuple(option for option, value in pairs if value is None)
    if positional[:2] not in GH_POSTS:
        return [], len(positional) > 1 and positional[1] in GH_READS
    texts = [_text(value) for option, value in pairs if option in GH_TEXTS and value is not None]
    files: list[str] = []
    for option, value in pairs:
        if option in GH_FILES and value is not None:
            read_texts, read_files = _read_from(value, command, cwd)
            texts += read_texts
            files += read_files
    return [_text_check(_gh_repo(pairs, command), cwd, texts, files)], True


def _gh_repo(pairs: list[tuple[str, str | None]], command: Command) -> str | None:
    """The repo ``gh`` posts to as ``owner/repo``: its ``-R`` option, or ``GH_REPO``, or else
    ``None`` for the repo of its folder."""
    repo = next((value for option, value in pairs if option in ("-R", "--repo")), None)
    repo = repo or command.assigned.get("GH_REPO") or os.environ.get("GH_REPO")
    if repo is None:
        return None
    return re.sub(r"^(?:https?://)?github\.com/", "", repo).removesuffix(".git")


def _gh_api(words: list[str], cwd: Folder, command: Command) -> list[Check]:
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
            texts.append(_text(value))
        elif option == "--input":
            source = value
        if source is not None:
            read_texts, read_files = _read_from(source, command, cwd)
            texts += read_texts
            files += read_files
    if method in (None, "GET") and not texts and not files:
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
