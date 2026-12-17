"""The leak-check skill's install step, which ``install.sh`` runs.

Each mode plans its changes from what the repo or home holds, then ``check`` reports them,
``diff`` shows them and ``write`` makes them, so nothing is written that was not shown first.
The config and settings edits change only their own lines: every other byte is kept.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
COPIES = ("leak_check.py", "staged.sh", "checkout.sh", "text.sh")
COPY_DIR = ".leak-check"
CONFIG = ".pre-commit-config.yaml"
ENTRY = f"sh {COPY_DIR}/staged.sh"
KAIZEN_ENTRY = "kaizen hook leak-check"
HOOK = (
    "- id: leak-check",
    "  name: leak check",
    f"  entry: {ENTRY}",
    "  language: system",
    "  pass_filenames: false",
)

HOME_FILE = "leak-check.toml"
ENV_VAR = "LEAK_CHECK_HOME"
KAIZEN_FILE = "kaizen.toml"
KAIZEN_ENV_VAR = "KAIZEN_HOME"
SETTINGS = ".claude/settings.json"


@dataclass(frozen=True)
class Change:
    """One file the write changes: *old* is ``None`` for a new file. *state* is the line
    ``check`` prints; *summary*, when set, is what ``diff`` shows in place of a new file's
    content; *mask* hides a value in the diff, such as another home's root."""

    path: str
    old: str | None
    new: str
    state: str
    summary: str | None = None
    mask: str | None = None


@dataclass
class Plan:
    changes: list[Change]
    findings: list[str]


class Finding(Exception):
    """A part the write leaves alone, for the user to settle."""


# The repo


def plan_repo(root: Path) -> Plan:
    changes = [change for name in COPIES if (change := _copy(root, name))]
    findings = []
    try:
        if config := _config(root):
            changes.append(config)
    except Finding as finding:
        findings.append(str(finding))
    return Plan(changes, findings)


def _copy(root: Path, name: str) -> Change | None:
    path = f"{COPY_DIR}/{name}"
    want = (SCRIPTS / name).read_text()
    target = root / path
    if not target.is_file():
        summary = f"new file {path}: a copy of the skill's {name}, {len(want.splitlines())} lines"
        return Change(path, None, want, f"missing: {path}", summary)
    held = target.read_text()
    return None if held == want else Change(path, held, want, f"differs: {path}")


def _config(root: Path) -> Change | None:
    file = root / CONFIG
    if not file.is_file():
        new = "repos:\n" + "\n".join(_local_item(2)) + "\n"
        return Change(CONFIG, None, new, f"missing: {CONFIG}")
    text = file.read_text()
    lines = text.splitlines()
    kaizen = _hook_span(lines, KAIZEN_ENTRY)
    has_entry = any(_entry_value(line) == ENTRY for line in lines)
    if kaizen and has_entry:
        start, end, _ = kaizen
        new_lines = lines[:start] + lines[end:]
        state = f"remove: kaizen's leak-check hook entry in {CONFIG}, beside the leak-check one"
    elif kaizen:
        start, end, column = kaizen
        new_lines = lines[:start] + _hook_at(column) + lines[end:]
        state = f"replace: kaizen's leak-check hook entry in {CONFIG}"
    elif has_entry:
        return None
    else:
        new_lines = _appended(lines)
        state = f"missing: the leak-check hook entry in {CONFIG}"
    return Change(CONFIG, text, "\n".join(new_lines) + "\n", state)


def _entry_value(line: str) -> str | None:
    match = re.match(r"\s*(?:-\s+)?entry:\s*(.*?)\s*(?:#.*)?$", line)
    if not match:
        return None
    value = match.group(1)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1]
    return value


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _content(line: str) -> bool:
    """Whether *line* holds YAML, not only blanks or a comment."""
    return bool(line.strip()) and not line.lstrip().startswith("#")


def _hook_span(lines: list[str], entry: str) -> tuple[int, int, int] | None:
    """``(start, end, column)`` of the hook item whose ``entry:`` is *entry*: its lines are
    ``lines[start:end]``, trailing blanks and comments left out, and its keys start at
    *column*."""
    at = next((i for i, line in enumerate(lines) if _entry_value(line) == entry), None)
    if at is None:
        return None
    column = lines[at].index("entry:")
    start = at
    while not re.match(rf" {{{column - 2}}}- +", lines[start]):
        start -= 1
        if start < 0 or (_content(lines[start]) and _indent(lines[start]) < column - 2):
            raise Finding(
                f"finding: {CONFIG} holds kaizen's leak-check entry in a form the install"
                f" can't edit; replace that hook with one whose entry is {ENTRY}"
            )
    end = at + 1
    while end < len(lines) and not (_content(lines[end]) and _indent(lines[end]) < column):
        end += 1
    while end > at + 1 and not _content(lines[end - 1]):
        end -= 1
    return start, end, column


def _hook_at(column: int) -> list[str]:
    """The leak-check hook item with its keys at *column*."""
    dash = " " * (column - 2) + "- "
    return [dash + HOOK[0][2:], *(" " * column + line[2:] for line in HOOK[1:])]


def _local_item(indent: int) -> list[str]:
    """A ``repo: local`` item of ``repos:``, at *indent*, holding the leak-check hook."""
    pad = " " * indent
    return [f"{pad}- repo: local", f"{pad}  hooks:", *_hook_at(indent + 6)]


def _appended(lines: list[str]) -> list[str]:
    """*lines* with a new ``repo: local`` item last in ``repos:``."""
    start = next((i for i, line in enumerate(lines) if re.match(r"repos:", line)), None)
    if start is None:
        return [*lines, "repos:", *_local_item(2)]
    if re.match(r"repos:\s*(#.*)?$", lines[start]) is None:
        raise Finding(
            f"finding: {CONFIG} holds repos: in a form other than a block list; add a local"
            f" hook whose entry is {ENTRY} by hand"
        )
    end = start + 1
    while end < len(lines) and not (
        _content(lines[end]) and _indent(lines[end]) == 0 and not lines[end].startswith("-")
    ):
        end += 1
    last = end
    while last > start + 1 and not (_content(lines[last - 1]) or lines[last - 1].startswith(" ")):
        last -= 1
    items = [line for line in lines[start + 1 : end] if re.match(r" *- ", line)]
    indent = _indent(items[0]) if items else 2
    return [*lines[:last], *_local_item(indent), *lines[last:]]


# The home


def plan_home(root: Path) -> Plan:
    changes: list[Change] = []
    findings: list[str] = []
    for part in (_home_file, _settings):
        try:
            if change := part(root):
                changes.append(change)
        except Finding as finding:
            findings.append(str(finding))
    return Plan(changes, findings)


def _home_file(root: Path) -> Change | None:
    kaizen = root / KAIZEN_FILE
    held = root / HOME_FILE
    if held.is_file():
        if kaizen.is_file():
            _report_drift(_leak_table(held), _leak_table(kaizen))
        return None
    if not kaizen.is_file():
        raise Finding(
            f"finding: no {HOME_FILE} and no {KAIZEN_FILE} to copy its [leak] table from;"
            f" write {HOME_FILE} by hand, as the skill shows"
        )
    leak = _leak_table(kaizen)
    if leak is None:
        raise Finding(f"finding: {KAIZEN_FILE} has no [leak] table to copy; write {HOME_FILE} by hand")
    return Change(HOME_FILE, None, _leak_text(kaizen.read_text(), leak), f"missing: {HOME_FILE}")


def _leak_table(file: Path) -> dict[str, object] | None:
    import tomllib

    try:
        data = tomllib.loads(file.read_text())
    except tomllib.TOMLDecodeError as exc:
        raise Finding(f"finding: {file.name} is not valid TOML: {exc}") from exc
    leak = data.get("leak")
    return leak if isinstance(leak, dict) else None


def _report_drift(held: dict[str, object] | None, kaizen: dict[str, object] | None) -> None:
    if held == kaizen:
        return
    keys = sorted(
        key for key in {*(held or {}), *(kaizen or {})} if (held or {}).get(key) != (kaizen or {}).get(key)
    )
    named = ", ".join(f"leak.{key}" for key in keys) or "leak"
    raise Finding(
        f"finding: the [leak] tables of {HOME_FILE} and {KAIZEN_FILE} differ ({named}); the leak"
        f" check reads {HOME_FILE} and kaizen's hooks read {KAIZEN_FILE}, so edit one to match"
    )


def _leak_text(text: str, leak: dict[str, object]) -> str:
    """The ``[leak]`` table of the TOML *text*, comments kept, or written afresh from *leak*
    when its text can't be cut out whole."""
    import tomllib

    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(r"\s*\[leak\]\s*(#.*)?$", line)), None)
    if start is not None:
        end = start + 1
        while end < len(lines) and not re.match(r"\s*\[", lines[end]):
            end += 1
        while end > start + 1 and not lines[end - 1].strip():
            end -= 1
        cut = "\n".join(lines[start:end]) + "\n"
        try:
            if tomllib.loads(cut).get("leak") == leak:
                return cut
        except tomllib.TOMLDecodeError:
            pass
    if not all(_strings(value) for value in leak.values()):
        raise Finding(
            f"finding: {KAIZEN_FILE}'s [leak] table holds values other than strings and lists of"
            f" strings; copy it into {HOME_FILE} by hand"
        )
    return "[leak]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in leak.items())


def _strings(value: object) -> bool:
    return isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))


def _home_path(root: Path) -> str:
    """*root* as a home writes it into its own files: from ``~`` when under the user's home."""
    user = Path.home().resolve()
    return f"~/{root.relative_to(user)}" if root.is_relative_to(user) else str(root)


def _settings(root: Path) -> Change | None:
    file = root / SETTINGS
    value = _home_path(root)
    if not file.is_file():
        new = json.dumps({"env": {ENV_VAR: value}}, indent=2) + "\n"
        return Change(SETTINGS, None, new, f"missing: {SETTINGS}")
    text = file.read_text()
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise Finding(f"finding: {SETTINGS} is not JSON; add env.{ENV_VAR} by hand") from exc
    if not isinstance(data, dict) or not isinstance(data.get("env", {}), dict):
        raise Finding(f"finding: {SETTINGS} or its env is not a JSON object; add env.{ENV_VAR} by hand")
    env = data.get("env", {})
    held = env.get(ENV_VAR)
    mask = None
    if held is None:
        state = f"missing: env.{ENV_VAR} in {SETTINGS}"
    elif isinstance(held, str) and held and _same_folder(held, root):
        return None
    else:
        state = f"differs: env.{ENV_VAR} in {SETTINGS} names another root"
        mask = json.dumps(held)
    new = _with_env_entry(text, value)
    want = {**data, "env": {**env, ENV_VAR: value}}
    if json.loads(new) != want:
        raise Finding(f"finding: could not edit {SETTINGS}; add env.{ENV_VAR} by hand")
    return Change(SETTINGS, text, new, state, mask=mask)


def _same_folder(path: str, root: Path) -> bool:
    if path == "~" or path.startswith("~/"):
        path = str(Path.home()) + path[1:]
    return Path(path).resolve() == root.resolve()


# JSON members, each as (key, key_start, value_start, value_end), so an edit keeps every other byte.
_WS = " \t\r\n"


def _skip(text: str, i: int) -> int:
    while i < len(text) and text[i] in _WS:
        i += 1
    return i


def _members(text: str, start: int) -> tuple[list[tuple[str, int, int, int]], int]:
    """The members of the object whose ``{`` is at *start*, and the index of its ``}``."""
    from json.decoder import scanstring

    decoder = json.JSONDecoder()
    out = []
    i = _skip(text, start + 1)
    if text[i] == "}":
        return out, i
    while True:
        key, key_end = scanstring(text, i + 1)
        value_start = _skip(text, _skip(text, key_end) + 1)
        _, value_end = decoder.raw_decode(text, value_start)
        out.append((key, i, value_start, value_end))
        i = _skip(text, value_end)
        if text[i] == "}":
            return out, i
        i = _skip(text, i + 1)


def _with_env_entry(text: str, value: str) -> str:
    """*text* with ``env.LEAK_CHECK_HOME`` set to *value*: the held value replaced, or a new
    member right after ``KAIZEN_HOME`` (else last in ``env``), or a new ``env`` last."""
    from json.decoder import scanstring

    encoded = json.dumps(value)
    top, top_close = _members(text, _skip(text, 0))
    env = next((m for m in reversed(top) if m[0] == "env"), None)
    if env is None:
        return _insert_member(text, top, top_close, '"env"', "{" + f'"{ENV_VAR}": {encoded}' + "}")
    members, close = _members(text, env[2])
    held = next((m for m in reversed(members) if m[0] == ENV_VAR), None)
    if held:
        return text[: held[2]] + encoded + text[held[3] :]
    beside = next((m for m in members if m[0] == KAIZEN_ENV_VAR), None)
    if beside and beside is not members[-1]:
        _, key_start, value_start, value_end = beside
        lead = text[text.rfind("{" if beside is members[0] else ",", 0, key_start) + 1 : key_start]
        sep = text[scanstring(text, key_start + 1)[1] : value_start]
        return text[:value_end] + "," + lead + f'"{ENV_VAR}"' + sep + encoded + text[value_end:]
    return _insert_member(text, members, close, f'"{ENV_VAR}"', encoded)


def _insert_member(
    text: str, members: list[tuple[str, int, int, int]], close: int, key: str, value: str
) -> str:
    """*text* with ``key: value`` added as the last member of the object closed at *close*, in
    the spacing of the member before it."""
    from json.decoder import scanstring

    if not members:
        opening = text.rfind("{", 0, close)
        return text[: opening + 1] + key + ": " + value + text[close:]
    _, key_start, value_start, value_end = members[-1]
    lead = text[text.rfind("{" if len(members) == 1 else ",", 0, key_start) + 1 : key_start]
    sep = text[scanstring(text, key_start + 1)[1] : value_start]
    if value.startswith("{") and "\n" in lead:
        # A new object spans lines as its siblings do, one level deeper than they are.
        indent = lead[lead.rfind("\n") + 1 :]
        opening = text.rfind("{", 0, close)
        outer = text[text.rfind("\n", 0, opening) + 1 : opening]
        unit = indent[len(outer) - len(outer.lstrip()) :] or "  "
        value = "{\n" + indent + unit + value[1:-1] + "\n" + indent + "}"
    return text[:value_end] + "," + lead + key + sep + value + text[value_end:]


# The modes


def _toplevel(path: Path | None) -> Path:
    cmd = ["git", "-C", str(path or Path.cwd()), "rev-parse", "--show-toplevel"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"install.sh: no git checkout at {path or Path.cwd()}: {result.stderr.strip()}")
    return Path(result.stdout.strip())


def check(plan: Plan) -> int:
    lines = [change.state for change in plan.changes] + plan.findings
    print("\n".join(lines) if lines else "in step")
    return 1 if lines else 0


def diff(plan: Plan) -> int:
    for change in plan.changes:
        if change.summary:
            print(change.summary)
            continue
        old = change.old or ""
        if change.mask:
            old = old.replace(change.mask, '"<another root>"')
        sys.stdout.writelines(
            difflib.unified_diff(
                old.splitlines(True),
                change.new.splitlines(True),
                change.path if change.old is not None else "/dev/null",
                f"{change.path} (proposed)",
            )
        )
    for finding in plan.findings:
        print(finding)
    return 0


def write(plan: Plan, root: Path) -> int:
    for change in plan.changes:
        target = root / change.path
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="") as file:
            file.write(change.new)
        print(f"written: {change.path}")
    for finding in plan.findings:
        print(finding)
    if not plan.changes and not plan.findings:
        print("in step")
    return 1 if plan.findings else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="install.sh")
    parser.add_argument("where", choices=("repo", "home"))
    parser.add_argument("mode", choices=("check", "diff", "write"))
    parser.add_argument("root", nargs="?", type=Path)
    args = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        print("refused: the install step needs Python 3.11 or later", file=sys.stderr)
        return 1
    root = _toplevel(args.root)
    plan = plan_repo(root) if args.where == "repo" else plan_home(root)
    if args.mode == "check":
        return check(plan)
    if args.mode == "diff":
        return diff(plan)
    return write(plan, root)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
