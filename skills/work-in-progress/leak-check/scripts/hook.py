"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, in a home's settings.

A command that may commit, push, tag, merge or post text is guarded: it runs only in ``FORM``,
whose target and text the hook reads exactly, and only when the skill's scripts pass it. Any
other form of a guarded command is blocked (exit 2), naming the form. Other commands pass.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

SCRIPTS = Path(__file__).resolve().parent
BLOCK = 2
FORM = (
    "run it alone, as one plain command: `git -C <absolute path> commit|push|tag|merge ...`"
    ' with text from -m "<plain text>" or -F <file>, or `gh issue|pr|release <verb>'
    ' -R <owner>/<repo> ...` with text from --title, --body or --comment "<plain text>", or'
    " --body-file <file>; no &&, ;, |, $, backquotes, here-documents, globs or ~"
)

VERBS = re.compile(
    r"\b(?:commit|push|tag|merge|send-pack|create|comment|edit|close|reopen|review|release|gist"
    r"|label)\b"
)
API_WRITE = re.compile(r"\bapi\b.*\s(?:-X|--method)[ =]?\w|\bapi\b.*\s(?:-[fF]|--field|--raw-field|--input)\b")
API_READ = re.compile(r"\s(?:-X|--method)[ =]?GET\b", re.I)
NAMES_GIT = re.compile(r"(?<![\w.-])(?:git|gh)(?![\w.])")
# A word is one or more of: bare characters, '...', or "..." with no $, backquote or backslash.
WORD_PART = re.compile(r"[\w./:@%+=,-]+|'[^']*'|\"[^\"$`\\]*\"")
# One bare character or one quoted string per step, so a match never backtracks.
WORD = re.compile(r"(?:[\w./:@%+=,-]|'[^']*'|\"[^\"$`\\]*\")+")

# The flags each guarded git command may take, beside its text options.
GIT_FLAGS = {
    "commit": set("-q --quiet --amend --no-edit -a --all -s --signoff --allow-empty".split()),
    "push": set("-u --set-upstream --tags --follow-tags -q --quiet -n --dry-run -d --delete".split())
    | {"--force-with-lease"},
    "tag": set("-a --annotate -s --sign -d --delete -f --force".split()),
    "merge": set("--no-ff --ff-only --no-edit -q --quiet --squash".split()),
}
GIT_TEXTS, GIT_FILES = {"-m", "--message"}, {"-F", "--file"}

# Each gh post: its options whose value is text, and those whose value is a file of text.
_BODY, _FILE, _COMMENT, _TITLE = {"-b", "--body"}, {"-F", "--body-file"}, {"-c", "--comment"}, {"-t", "--title"}
_NOTES = (_TITLE | {"-n", "--notes"}, {"-F", "--notes-file"})
GH_POSTS = {
    **{(noun, verb): (_TITLE | _BODY, _FILE) for noun in ("issue", "pr") for verb in ("create", "edit")},
    **{(noun, verb): (_COMMENT, set()) for noun in ("issue", "pr") for verb in ("close", "reopen")},
    ("issue", "comment"): (_BODY, _FILE), ("pr", "comment"): (_BODY, _FILE),
    ("pr", "review"): (_BODY, _FILE), ("pr", "merge"): ({"-t", "--subject"} | _BODY, _FILE),
    ("release", "create"): _NOTES, ("release", "edit"): _NOTES,
}
GH_READS = {"view", "list", "status", "checks", "diff", "download"}
# Options that send text the hook doesn't read.
GH_UNREAD = set("--fill --fill-first --fill-verbose --generate-notes --notes-from-tag -T"
                " --template -e --editor -w --web --recover".split())
REPO = re.compile(r"[\w.-]+/[\w.-]+")


class Blocked(Exception):
    """The command must not run; the message says why, for the agent."""


class Check(NamedTuple):
    """A script to run from *folder*; the ``text`` script checks *files* and *texts*."""

    script: str
    folder: Path
    args: list[str]
    files: tuple[str, ...] | list[str] = ()
    texts: tuple[str, ...] | list[str] = ()


def main() -> int:
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
        if guarded(command):
            for check in checks(words(command), Path(data.get("cwd") or os.getcwd())):
                run(check)
    except Blocked as blocked:
        print(f"leak-check hook: blocked: {blocked}", file=sys.stderr)
        return BLOCK
    except Exception as exc:  # noqa: BLE001 - a hard stop fails closed
        print(f"leak-check hook: blocked, since the hook failed: {exc!r}", file=sys.stderr)
        return BLOCK
    return 0


def guarded(command: str) -> bool:
    """Whether *command* may commit, push, tag, merge or post text: it names a guarded verb, and
    git or gh, or something that could hide them, such as ``$``, a backquote or ``eval``."""
    plain = re.sub(r"['\"\\]", "", command)
    if API_WRITE.search(plain) and not API_READ.search(plain):
        return True
    hides = re.search(r"[$`\\]|\beval\b", command)
    return bool(VERBS.search(plain) and (NAMES_GIT.search(plain) or hides))


def words(command: str) -> list[str]:
    """The words of *command*, which must be one plain command; blocks any other shape."""
    result, index, command = [], 0, command.strip()
    while index < len(command):
        word = WORD.match(command, index)
        if not word or command[word.end() : word.end() + 1] not in ("", " ", "\t"):
            raise Blocked(f"the command is not one plain command; {FORM}")
        parts = WORD_PART.findall(word.group())
        result.append("".join(p[1:-1] if p[0] in "'\"" else p for p in parts))
        index = len(command) - len(command[word.end() :].lstrip(" \t"))
    return result


def checks(argv: list[str], cwd: Path) -> list[Check]:
    """The checks for *argv* in its allowed form; blocks any other form."""
    if argv[:2] == ["git", "-C"] and len(argv) > 3:
        return _git(Path(argv[2]), argv[3], argv[4:])
    if argv[:1] == ["gh"] and len(argv) > 2:
        return _gh(argv[1:], cwd)
    raise Blocked(f"a guarded command must start `git -C <absolute path>` or `gh`; {FORM}")


def _git(path: Path, verb: str, rest: list[str]) -> list[Check]:
    if not path.is_absolute() or not path.is_dir():
        raise Blocked(f"{path} is not an absolute path to a folder; {FORM}")
    if verb.startswith("-") or verb == "send-pack" or {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"} & set(os.environ):
        raise Blocked(f"git {verb} is not allowed in a guarded command, or a GIT_* variable picks the repo; {FORM}")
    if verb not in GIT_FLAGS:
        return []
    texts, files, positional = _options(rest, GIT_FLAGS[verb], GIT_TEXTS, GIT_FILES, path)
    if verb == "push":
        if positional and re.search(r"[/:@]", positional[0]):
            raise Blocked(f"push to a named remote, such as origin, not a URL or path; {FORM}")
        return [Check("checkout", path, [str(path)])]
    if verb == "commit" and positional:
        raise Blocked(f"stage the files with git add first, then commit with no paths; {FORM}")
    found = [Check("staged", path, [])] if verb == "commit" else []
    if verb == "commit" and {"-a", "--all"} & set(rest):
        found.append(Check("checkout", path, [str(path)]))
    return [*found, Check("text", path, [], files, texts)]


def _gh(rest: list[str], cwd: Path) -> list[Check]:
    at = [i for i, word in enumerate(rest) if word in ("-R", "--repo")]
    repo = rest[at[0] + 1] if len(at) == 1 and at[0] + 1 < len(rest) else ""
    rest = rest if not at else rest[: at[0]] + rest[at[0] + 2 :]
    if len(rest) > 1 and rest[1] in GH_READS:
        return []
    if not REPO.fullmatch(repo) or any(word.startswith("--repo") for word in rest):
        raise Blocked(f"a gh command must name its repo once, with -R <owner>/<repo>; {FORM}")
    post = GH_POSTS.get((rest[0], rest[1]) if len(rest) > 1 else ("", ""))
    if post is None:
        raise Blocked(f"the hook checks only gh issue, pr and release posts; {FORM}")
    if unread := GH_UNREAD & set(rest):
        raise Blocked(f"{sorted(unread)[0]} sends text the hook can't read; {FORM}")
    if short := [w for w in rest if re.fullmatch(r"-[^-].+", w)]:
        raise Blocked(f"write {short[0]} as an option and its value apart; {FORM}")
    texts, files, positional = _options(rest[2:], None, *post, cwd)
    if any("://" in word or "github.com" in word for word in positional):
        raise Blocked(f"name the issue or PR by number, not by URL; {FORM}")
    return [Check("text", Path.cwd(), ["--repo", repo], files, texts)]


def _options(
    argv: list[str], flags: set[str] | None, text_options: set[str], file_options: set[str], base: Path
) -> tuple[list[str], list[str], list[str]]:
    """The texts, files (from *base*) and positional words of *argv*; with *flags*, any other
    option blocks."""
    texts, files, positional = [], [], []
    rest = iter(argv)
    for word in rest:
        option, equals, value = word.partition("=") if word.startswith("--") else (word, "", "")
        if option in text_options | file_options:
            value = value if equals else next(rest, "")
            if option in text_options:
                texts.append(value)
            elif (base / value).is_file() and not value.startswith("/dev/"):
                files.append(str(base / value))
            else:
                raise Blocked(f"{value!r} is not a file; write the text to a file first; {FORM}")
        elif word.startswith("-") and flags is not None and word not in flags:
            raise Blocked(f"the hook doesn't allow {word} here; {FORM}")
        elif not word.startswith("-"):
            positional.append(word)
    return texts, files, positional


def run(check: Check) -> None:
    """Runs *check*'s script; raises ``Blocked`` with its findings when it refuses."""
    if check.script == "text" and not check.files and not check.texts:
        return
    env = dict(os.environ)
    if not env.get("LEAK_CHECK_HOME") and env.get("CLAUDE_PROJECT_DIR"):
        env["LEAK_CHECK_HOME"] = env["CLAUDE_PROJECT_DIR"]
    with tempfile.TemporaryDirectory() as temp:
        texts = [Path(temp) / f"text{n}.txt" for n in range(len(check.texts))]
        for file, text in zip(texts, check.texts):
            file.write_text(text)
        result = subprocess.run(
            ["sh", str(SCRIPTS / f"{check.script}.sh"), *check.args, *check.files, *map(str, texts)],
            cwd=check.folder, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )
    if result.returncode != 0:
        raise Blocked(f"the leak check's {check.script} script refused:\n{result.stderr.strip()}")


if __name__ == "__main__":
    sys.exit(main())
