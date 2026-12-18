"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, in a home's settings.

A command that may commit, push, tag, merge or post text is guarded: it runs only in ``FORM``,
whose target and text the hook reads exactly, and only when the skill's scripts pass it. Any
other form of a guarded command is blocked (exit 2), naming the form. Other commands pass.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BLOCK = 2
FORM = (
    "run it alone, as one plain command: `git -C <absolute path> commit|push|tag|merge ...`"
    ' with its message from -m "<plain text>" or -F <file>, or `gh issue|pr|release <verb>'
    ' -R <owner>/<repo> ...`, -R right after the verb, with text from --title, --body, --comment,'
    ' --subject or --notes "<plain text>", or --body-file <file>; no &&, ;, |, $, backquotes,'
    " here-documents or globs"
)

VERBS = re.compile(
    r"(?<!\w)(?:commit|push|tag|merge|create|comment|edit|close|reopen|review|release|gist|label"
    r"|alias|api|am|commit-tree|subtree|lfs|submodule|filter-branch|notes|exec|send-pack|http-push"
    r"|develop|workflow|rename|fork|transfer|copy|variable|sync|revert)(?![\w-])"
)
NAMES_GIT = re.compile(r"(?<![\w.-])(?:git|gh)(?![\w.])")
HIDES = re.compile(r"[$`\\?*\[{]|\beval\b")
# One bare character or one quoted string per step, so a match never backtracks.
WORD = re.compile(r"(?:[\w./:@%+=,-]|'[^']*'|\"[^\"$`\\]*\")+")
READS = {"grep", "ls", "cat", "head", "tail", "wc", "echo", "printf"}
GIT_READS = {"status", "diff", "log", "show", "grep", "merge-base", "rev-parse", "blame"}
GH_READS = {"view", "list", "status", "checks", "diff", "download"}

# The flags each guarded git command may take, beside -m and -F; none lets git write a message.
GIT_FLAGS = {
    "commit": "-q --quiet --amend -a --all -s --signoff --allow-empty",
    "push": "-u --set-upstream --tags --follow-tags -q --quiet -n --dry-run --force-with-lease",
    "tag": "-a --annotate -s --sign -d --delete -f --force",
    "merge": "--no-ff --ff-only -q --quiet --squash",
}
# Each gh post's options whose value is text, and those whose value is a file of text.
_TEXT, _FILE = "-t --title -b --body", "-F --body-file"
GH_POSTS = {
    **{(n, v): (_TEXT, _FILE) for n in ("issue", "pr") for v in ("create", "edit", "comment", "review")},
    ("pr", "revert"): (_TEXT, _FILE),
    **{(n, v): ("-c --comment", "") for n in ("issue", "pr") for v in ("close", "reopen")},
    ("pr", "merge"): ("-t --subject -b --body", _FILE),
    **{("release", v): ("-t --title -n --notes", "-F --notes-file") for v in ("create", "edit")},
}
GH_UNREAD = set("--fill --fill-first --fill-verbose --generate-notes --notes-from-tag -T --template"
                " -e --editor -w --web --recover".split())
GITHUB = re.compile(r"(?i)^(?:\w+://)?(?:[\w.-]+@)?(?:ssh\.)?github\.com(?::\d+)?[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$")


class Blocked(Exception):
    """The command must not run; the message says why, for the agent."""


def main() -> int:
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
        if guarded(command):
            for script, folder, args, texts in checks(words(command), Path(data.get("cwd") or os.getcwd())):
                run(script, folder, args, texts)
    except Blocked as blocked:
        print(f"leak-check hook: blocked: {blocked}", file=sys.stderr)
        return BLOCK
    except Exception as exc:  # noqa: BLE001 - a hard stop fails closed
        print(f"leak-check hook: blocked, since the hook failed: {exc!r}", file=sys.stderr)
        return BLOCK
    return 0


def guarded(command: str) -> bool:
    """Whether *command* names a guarded verb, and git or gh or something that could hide them,
    such as ``$``, a glob, a backquote or ``eval``."""
    plain = re.sub(r"['\"\\]", "", command)
    return bool(VERBS.search(plain) and (NAMES_GIT.search(plain) or HIDES.search(command)))


def words(command: str) -> list[str]:
    """The words of *command*, which must be one plain command; blocks any other shape."""
    result, index, command = [], 0, command.strip()
    while index < len(command):
        word = WORD.match(command, index)
        if not word or word.group()[0] == "=" or command[word.end() : word.end() + 1] not in ("", " ", "\t"):
            raise Blocked(f"the command is not one plain command; {FORM}")
        result.append(shlex.split(word.group())[0])
        index = len(command) - len(command[word.end() :].lstrip(" \t"))
    return result


def checks(argv: list[str], cwd: Path) -> list[tuple[str, Path, list[str], list[str]]]:
    """The scripts to run for *argv*, ``(script, folder, args, texts)``; blocks a guarded
    command in any form but ``FORM``. A command that only reads passes."""
    git_verb = argv[3] if argv[:2] == ["git", "-C"] and len(argv) > 3 else "".join(argv[1:2])
    runs_pager = any(w.startswith(("-O", "--open-files-in-pager")) for w in argv)
    if argv[0] in READS or (argv[0] == "git" and git_verb in GIT_READS and not runs_pager):
        return []
    if argv[:2] == ["git", "-C"] and git_verb in GIT_FLAGS:
        return _git(Path(argv[2]), git_verb, argv[4:])
    if argv[0] == "gh" and len(argv) > 2:
        return _gh(argv[1:], cwd)
    raise Blocked(f"the hook allows only git commit, push, tag and merge, and gh posts; {FORM}")


def _git(path: Path, verb: str, rest: list[str]) -> list[tuple[str, Path, list[str], list[str]]]:
    if not path.is_absolute() or not path.is_dir() or {"GIT_DIR", "GIT_WORK_TREE"} & set(os.environ):
        raise Blocked(f"{path} is not an absolute path to a folder, or GIT_DIR is set; {FORM}")
    found = _options(rest, {"-m": "text", "--message": "text", "-F": "file", "--file": "file"},
                     GIT_FLAGS[verb].split(), path)
    texts, files, positional = found["text"], found["file"], found["positional"]
    if verb == "push":
        repo = _push_repo(path, positional[0] if positional else "")
        return [("checkout", path, [str(path), *(["--repo", repo] if repo else [])], []),
                *([("text", path, [], positional[1:])] if positional[1:] else [])]
    if verb == "commit" and positional:
        raise Blocked(f"stage the files with git add in a call of its own, then commit; {FORM}")
    writes_message = verb != "tag" or bool({"-a", "--annotate", "-s", "--sign"} & set(rest))
    if writes_message and not texts + files:
        raise Blocked(f"give the {verb} message with -m or -F, so the hook can read it; {FORM}")
    checks_ = [("staged", path, [], [])] if verb == "commit" else []
    if verb == "commit" and {"-a", "--all"} & set(rest):
        checks_.append(("checkout", path, [str(path)], []))
    return checks_ + ([("text", path, files, texts + positional)] if files or texts + positional else [])


def _push_repo(path: Path, remote: str) -> str | None:
    """The GitHub ``owner/repo`` the push sends to, or ``None`` for a local path."""
    urls = subprocess.run(["git", "-C", str(path), "remote", "get-url", "--push", "--all", remote or "-"],
                          capture_output=True, text=True)
    if not re.fullmatch(r"[\w.-]+", remote) or urls.returncode != 0 or not urls.stdout.strip():
        raise Blocked(f"name a remote of {path} to push to, such as origin, not a URL; {FORM}")
    distinct = set(urls.stdout.splitlines())
    repos = {(match.group(1) if (match := GITHUB.search(url)) else None) for url in distinct}
    if len(repos) > 1 or (len(distinct) > 1 and None in repos):
        raise Blocked(f"remote {remote} pushes to more than one repo; give it one push URL; {FORM}")
    if None in repos and not distinct.pop().startswith(("/", "file://")):
        raise Blocked(f"remote {remote} pushes to a URL that is not a GitHub repo or a local path; {FORM}")
    return repos.pop()


def _gh(rest: list[str], cwd: Path) -> list[tuple[str, Path, list[str], list[str]]]:
    if len(rest) > 1 and rest[1] in GH_READS and rest[0] != "api":
        return []
    if rest[0] == "api":
        methods = [(w, "".join(rest[i + 1 : i + 2])) for i, w in enumerate(rest) if w.startswith(("-X", "--method"))]
        posts = any(w.startswith(("-f", "-F", "--field", "--raw-field", "--input")) for w in rest)
        if all(w in ("-X", "--method") and v.upper() == "GET" for w, v in methods) and (methods or not posts):
            return []
        raise Blocked(f"the hook doesn't allow gh api writes; use gh issue, pr or release; {FORM}")
    text_options, file_options = GH_POSTS.get(tuple(rest[:2]), (None, None))  # type: ignore[arg-type]
    if text_options is None:
        raise Blocked(f"the hook checks only gh issue, pr and release posts; {FORM}")
    if unread := GH_UNREAD & set(rest):
        raise Blocked(f"{sorted(unread)[0]} sends text the hook can't read; {FORM}")
    kinds = {**dict.fromkeys(text_options.split(), "text"), **dict.fromkeys(file_options.split(), "file"),
             "-R": "repo", "--repo": "repo"}
    found = _options(rest[2:], kinds, None, cwd)
    repo_first = rest[2:3] in (["-R"], ["--repo"]) and len(found["repo"]) == 1
    if not repo_first or not re.fullmatch(r"[\w.-]+/[\w.-]+", found["repo"][0]):
        raise Blocked(f"a gh post must name its repo once, with -R <owner>/<repo> right after the verb; {FORM}")
    if rest[0] == "release" and len(found["positional"]) > 1:
        raise Blocked(f"the hook doesn't check release assets; upload them in a call of its own; {FORM}")
    if any("://" in word or "github.com" in word for word in found["positional"]):
        raise Blocked(f"name the issue or PR by number, not by URL; {FORM}")
    return [("text", Path.cwd(), ["--repo", found["repo"][0], *found["file"]], found["text"] + found["positional"])]


def _options(argv: list[str], kinds: dict[str, str], flags: list[str] | None, base: Path) -> dict[str, list[str]]:
    """*argv*'s option values by kind (``text``, ``file`` from *base*, ``repo``) and its
    ``positional`` words. With *flags*, any other option blocks."""
    found: dict[str, list[str]] = {"text": [], "file": [], "repo": [], "positional": []}
    rest = iter(argv)
    for word in rest:
        option, equals, value = word.partition("=") if word.startswith("--") else (word, "", "")
        if option in kinds:
            value = value if equals else next(rest, "")
            if kinds[option] == "file":
                if not (base / value).is_file() or value.startswith("/dev/"):
                    raise Blocked(f"{value!r} is not a file; write the text to a file first; {FORM}")
                value = str(base / value)
            found[kinds[option]].append(value)
        elif re.fullmatch(r"-\w\S+", word) or (word.startswith("-") and flags is not None and word not in flags):
            raise Blocked(f"the hook doesn't allow {word} here; write each option apart; {FORM}")
        elif not word.startswith("-"):
            found["positional"].append(word)
        elif flags is None:
            found["text"].append(word)
    return found


def run(script: str, folder: Path, args: list[str], texts: list[str]) -> None:
    """Runs *script* from *folder* on *args* and *texts*; blocks with its findings when it refuses."""
    env = dict(os.environ)
    if not env.get("LEAK_CHECK_HOME") and env.get("CLAUDE_PROJECT_DIR"):
        env["LEAK_CHECK_HOME"] = env["CLAUDE_PROJECT_DIR"]
    with tempfile.TemporaryDirectory() as temp:
        files = [Path(temp) / f"text{n}.txt" for n in range(len(texts))]
        for file, text in zip(files, texts):
            file.write_text(text)
        result = subprocess.run(["sh", str(SCRIPTS / f"{script}.sh"), *args, *map(str, files)],
                                cwd=folder, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if result.returncode != 0:
        raise Blocked(f"the leak check's {script} script refused:\n{result.stderr.strip()}")


if __name__ == "__main__":
    sys.exit(main())
