"""The leak check as a Claude Code ``PreToolUse`` hook on ``Bash``, in a home's settings.

A command is guarded when one of its segments is a git or gh write, or when something in it,
such as ``$(...)``, a shell or a wrapper, could hide one. A guarded command runs only in
``FORM``, whose target and text the hook reads exactly, and only when the skill's scripts pass
it. Any other form of a guarded command is blocked (exit 2), naming the form. Other commands pass.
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

_GIT_VERBS = "commit|push|tag|merge|am|commit-tree|subtree|lfs|submodule|filter-branch|notes|send-pack|http-push|revert"
VERBS = re.compile(
    rf"(?<!\w)(?:{_GIT_VERBS}|create|comment|edit|close|reopen|review|release|gist|label|alias|api|exec"
    r"|develop|workflow|rename|fork|transfer|copy|variable|sync|new)(?![\w-])"
)
GIT_WORD = re.compile(rf"(?<![\w./-])(?:git-)?(?:{_GIT_VERBS})(?![\w./-])")
NAMES_GIT = re.compile(r"(?<![\w.-])(?:git|gh)(?![\w.])")
READERS = {"grep", "rg", "echo", "printf", "cat", "head", "tail", "wc", "jq", "ls", "cd", "test", "["}
PAGER = ("-O", "--open-files-in-pager")
GIT_VALUED = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish"}
SHELL_VALUED = {"<", ">", "-o", "+o", "-O", "+O", "--rcfile", "--init-file"}
HIDES = re.compile(r"[$`*?\[{]")
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*\+?=")
HEREDOC = re.compile(r"<<(-?)[ \t]*((?:'[^'\n]*'|\"[^\"\n]*\"|\\.|[^\s;&|()<>])+)")
# One bare character or one quoted string per step, so a match never backtracks.
WORD = re.compile(r"(?:[\w./:@%+=,-]|'[^']*'|\"[^\"$`\\]*\")+")
GIT_READS = {"status", "diff", "log", "show", "grep", "merge-base", "rev-parse", "blame"}
GH_READS = {"view", "list", "status", "checks", "diff", "download", "checkout"}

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
    **{("release", v): ("-t --title -n --notes --notes-start-tag --target --discussion-category", "-F --notes-file")
       for v in ("create", "edit")},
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
    """Whether a segment of *command* is a git or gh write, or could hide one. A command that
    names no guarded verb, even in quotes, and holds no ``$``, backquote, glob or brace, is not."""
    if not VERBS.search(re.sub(r"['\"\\]", "", command)) and not HIDES.search(command):
        return False
    try:
        return any(map(_segment_guarded, _lex(command, 0, "")[0]))
    except ValueError:
        return True


def _lex(command: str, i: int, closer: str) -> tuple[list[list[tuple[str, str]]], int]:
    """The segments of *command* from *i* to an unquoted *closer* or its end, and the index after
    it. Segments split at ``; & | ( )`` and newlines, and hold ``(raw, value)`` words, with ``<``
    and ``>`` words of their own; each ``$(...)``, backquote or ``<(...)`` adds its own segments,
    and here-document bodies and comments are left out. Raises ``ValueError`` on what it can't
    follow, such as an unclosed quote, a zsh glob qualifier or ``$(`` in a here-document."""
    segments: list[list[tuple[str, str]]] = [[]]
    inner: list[list[tuple[str, str]]] = []
    raw = value = ""
    docs: list[tuple[str, bool, bool]] = []
    depth = 0
    while i < len(command):
        c, start = command[i], i
        if c == closer and not depth:
            break
        if c == "`" or command[i : i + 2] in ("$(", "<(", ">("):
            found, i = _lex(command, i + 1 + (c != "`"), "`" if c == "`" else ")")
            inner += found
            raw, value = raw + command[start:i], value + command[start:i]
        elif c == "'":
            if not (quoted := re.compile(r"'([^']*)'").match(command, i)):
                raise ValueError("an unclosed quote")
            raw, value, i = raw + quoted[0], value + quoted[1], quoted.end()
        elif c == '"':
            i += 1
            while command[i : i + 1] not in ('"', ""):
                if command[i] == "`" or command[i : i + 2] == "$(":
                    found, i = _lex(command, i + 1 + (command[i] == "$"), "`" if command[i] == "`" else ")")
                    inner += found
                else:
                    i += 2 if command[i] == "\\" else 1
            if i >= len(command):
                raise ValueError("an unclosed quote")
            raw, value = raw + command[start : i + 1], value + re.sub(r'\\([$`"\\\n])', r"\1", command[start + 1 : i])
            i += 1
        elif c == "\\":
            raw, value, i = raw + command[i : i + 2], value + command[i + 1 : i + 2].strip("\n"), i + 2
        elif c == "#" and not raw:
            i = command.find("\n", i) % (len(command) + 1)
        elif c in " \t\n;&|()<>":
            if c == "(" and (raw or segments[-1]):
                raise ValueError("a ( inside a command, such as a zsh glob qualifier")
            if raw:
                segments[-1].append((raw, value))
                raw = value = ""
            if doc := HEREDOC.match(command, i):
                delimiter = re.sub(r"['\"\\]", "", doc[2])
                docs.append((delimiter, delimiter != doc[2], bool(doc[1])))
                segments[-1].append((doc[0], doc[0]))
                i = doc.end()
                continue
            depth += (c == "(") - (c == ")" and depth > 0)
            if c in "<>":
                segments[-1].append((c, c))
            elif c not in " \t" and segments[-1]:
                segments.append([])
            i += 1
            while c == "\n" and docs:
                delimiter, quoted_delimiter, dash = docs.pop(0)
                while i < len(command):
                    end = command.find("\n", i) % (len(command) + 1)
                    line, i = command[i:end], end + 1
                    if (line.lstrip("\t") if dash else line) == delimiter:
                        break
                    if not quoted_delimiter and re.search(r"`|\$[({]", line):
                        raise ValueError("a substitution in a here-document")
        else:
            raw, value, i = raw + c, value + c, i + 1
    if closer and i >= len(command):
        raise ValueError(f"no closing {closer}")
    if raw:
        segments[-1].append((raw, value))
    return [segment for segment in segments if segment] + inner, i + bool(closer)


def _segment_guarded(segment: list[tuple[str, str]]) -> bool:
    """Whether *segment* is a git or gh write, or could hide one: a shell or ``eval`` that runs
    text the hook can't see, a word that could be git or gh, such as a variable, a path or a
    wrapper's argument, followed by a write, or, but for a reader such as grep, an argument that
    names git or gh and a guarded verb, which an interpreter or a runner such as ssh could run."""
    start = next((n for n, (raw, _) in enumerate(segment) if not ASSIGNMENT.match(raw)), len(segment))
    if segment[start:] and segment[start][1].rsplit("/", 1)[-1] not in READERS | {"git", "gh"} and any(
            NAMES_GIT.search(v) and VERBS.search(v) for _, v in segment[start + 1 :]):
        return True
    for n in range(start, len(segment)):
        raw, value = segment[n]
        name, rest = value.lstrip("=").rsplit("/", 1)[-1], [v for _, v in segment[n + 1 :]]
        if n == start and raw in ("git", "gh"):
            return _git_writes(rest) if raw == "git" else _gh_writes(rest)
        shell = name in SHELLS or (n == start and name in ("source", "."))
        if name == "eval" or (n == start and name == "alias") or (
                shell and (not _script(rest) or any(re.fullmatch(r"-\w*[cs]\w*", w) for w in rest))):
            return True
        if n == start and name.startswith("git-"):
            name, rest = "git", [name[4:], *rest]
        if name in ("git", "gh") or HIDES.search(raw) or raw[:1] == "=":
            spawns = n > start and segment[start][1].rsplit("/", 1)[-1] in ("xargs", "parallel")
            named = n == start or name in ("git", "gh")
            if spawns or (name != "gh" and _git_writes(rest, named)) or (name != "git" and _gh_writes(rest, named)):
                return True
    return False


def _script(rest: list[str]) -> bool:
    """Whether a shell given *rest* runs a script file, rather than commands from its input."""
    return any(not (w[:1] in "-+<>" or w.startswith("/dev/") or "".join(rest[k - 1 : k]) in SHELL_VALUED
                    or (w.isdigit() and rest[k + 1 : k + 2] in (["<"], [">"])))
               for k, w in enumerate(rest))


def _git_writes(rest: list[str], named: bool = True) -> bool:
    """Whether ``git`` with *rest* may write: a guarded command, or an alias, a pager or command
    text that could run one, or, when git is *named*, a command spelled with ``$``, a glob or a
    brace. A read's own arguments are not looked at."""
    n = 0
    while n < len(rest) and rest[n].startswith("-"):
        n += 2 if rest[n] in GIT_VALUED else 1
    options, command, args = rest[:n], "".join(rest[n : n + 1]), rest[n + 1 :]
    if named and HIDES.search(command):
        return True
    if command == "merge" and args in (["--abort"], ["--quit"], ["--continue"]) and options[::2] in ([], ["-C"]):
        return False
    pager = any(w.startswith(PAGER) for w in args)
    return any(GIT_WORD.search(w) or "alias." in w or w.startswith(PAGER) or (re.search(r"[\s=!]", w) and VERBS.search(w))
               for w in (options if command in GIT_READS and not pager else rest))


def _gh_writes(rest: list[str], named: bool = True) -> bool:
    """Whether ``gh`` with *rest* may post: a ``gh api`` write, or a guarded noun or verb in its
    first three words that are not options, or, when gh is *named*, one spelled with ``$``, a
    glob or a brace."""
    if rest[:1] == ["api"]:
        methods = [(w, "".join(rest[i + 1 : i + 2])) for i, w in enumerate(rest) if w.startswith(("-X", "--method"))]
        posts = any(w.startswith(("-f", "-F", "--field", "--raw-field", "--input")) for w in rest)
        return not (all(w in ("-X", "--method") and v.upper() == "GET" for w, v in methods) and (methods or not posts))
    if rest[1:2] and rest[1] in GH_READS:
        return False
    names = [w for w in rest if not w.startswith("-")][:3]
    return any(VERBS.fullmatch(w) or (named and n < 2 and HIDES.search(w)) for n, w in enumerate(names))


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
    command in any form but ``FORM``."""
    if argv[:2] == ["git", "-C"] and len(argv) > 3 and argv[3] in GIT_FLAGS:
        return _git(Path(argv[2]), argv[3], argv[4:])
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
    writes_message = {"commit": True, "merge": "--ff-only" not in rest or "--no-ff" in rest}.get(
        verb, bool({"-a", "--annotate", "-s", "--sign"} & set(rest)))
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
    if rest[0] == "api":
        raise Blocked(f"the hook doesn't allow gh api writes; use gh issue, pr or release; {FORM}")
    text_options, file_options = GH_POSTS.get(tuple(rest[:2]), (None, None))  # type: ignore[arg-type]
    if text_options is None:
        raise Blocked(f"the hook checks only gh issue, pr and release posts; {FORM}")
    if unread := GH_UNREAD & {w.partition("=")[0] for w in rest}:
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
