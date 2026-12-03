#!/bin/sh
#
# kaizen-home.sh: checks, prints or writes the env.KAIZEN_HOME entry of the
# home's .claude/settings.json, set to the home path. Run it from anywhere in
# the home's repo:
#
#   sh <skill base directory>/scripts/kaizen-home.sh check
#   sh <skill base directory>/scripts/kaizen-home.sh diff
#   sh <skill base directory>/scripts/kaizen-home.sh write
#
# The home path is the root from git, written from ~ when it is under $HOME.
#
# check prints one line: `missing: no settings file`, `missing: no env`,
# `missing: no KAIZEN_HOME`, `differs: the home's root in another form`,
# `differs: another root` or `in step`, and exits 1 when the file needs a
# write. It never prints the value of an entry naming another root, which may
# be another home's.
#
# diff prints the draft: the unified diff of the file the write would make, or
# the whole file when it is absent, and nothing when it is in step. An entry
# naming another root shows as "<another root>" in it, as does any other
# string in the file equal to that root. write writes the draft in place,
# through any link, and prints `written:` or `in step:`.
#
# The draft changes only the text of that one entry: the value of an existing
# entry is replaced; a missing entry is added as env's last member, or a
# missing env as the file's last member, in the indent and spacing of the
# members beside it. Every other byte of the file is kept, so compact arrays
# stay compact. The draft is parsed before it is written and must equal the
# file with only that entry changed. An absent file is created with a
# two-space indent and a trailing newline.
#
# A file that is not a JSON object, or whose env is not an object, is a
# finding: every mode prints a `finding:` line, writes nothing and exits 2.
# Needs python3, standard library only.

. "$(dirname "$0")/lib.sh"

if [ "$#" -ne 1 ]; then
  echo "usage: kaizen-home.sh check|diff|write" >&2
  exit 2
fi
need_mode kaizen-home.sh "$1" check diff write
if ! command -v python3 >/dev/null 2>&1; then
  echo "kaizen-home.sh: python3 not found" >&2
  exit 2
fi
root=$(home_root) || exit 2

MODE=$1 ROOT=$root HPATH=$(home_path "$root") python3 - <<'PY'
import difflib, json, os, sys
from json.decoder import scanstring

mode, root, hpath = os.environ["MODE"], os.environ["ROOT"], os.environ["HPATH"]
name = ".claude/settings.json"
path = os.path.join(root, name)
decoder = json.JSONDecoder()
WS = " \t\r\n"


def finding(why):
    print("finding: " + why)
    sys.exit(2)


def real(p):
    if p == "~" or p.startswith("~/"):
        p = os.environ["HOME"] + p[1:]
    return os.path.realpath(p)


def skip(text, i):
    while i < len(text) and text[i] in WS:
        i += 1
    return i


def members(text, start):
    """The members of the object whose `{` is at start, each as
    (key, key_start, value_start, value_end), and the index of its `}`."""
    out = []
    i = skip(text, start + 1)
    if text[i] == "}":
        return out, i
    while True:
        key, key_end = scanstring(text, i + 1)
        colon = skip(text, key_end)
        value_start = skip(text, colon + 1)
        _, value_end = decoder.raw_decode(text, value_start)
        out.append((key, i, value_start, value_end))
        i = skip(text, value_end)
        if text[i] == "}":
            return out, i
        i = skip(text, i + 1)


def line_indent(text, i):
    start = text.rfind("\n", 0, i) + 1
    j = start
    while j < len(text) and text[j] in " \t":
        j += 1
    return text[start:j]


def unit_indent(text):
    for line in text.splitlines():
        stripped = line.lstrip(" \t")
        if stripped and len(stripped) < len(line):
            return line[: len(line) - len(stripped)]
    return "  "


def add_member(text, members_, close, key_json, value_json, value_lines):
    """text with the member key_json: value added last to the object whose
    members and closing `}` are given. value_lines(indent) renders a value
    that spans lines at that indent."""
    if members_:
        _, key_start, value_start, value_end = members_[-1]
        prev = members_[-2][3] if len(members_) > 1 else None
        if prev is not None:
            lead = text[skip(text, prev) + 1 : key_start]
        else:
            lead = text[text.rfind("{", 0, key_start) + 1 : key_start]
        key_end = scanstring(text, key_start + 1)[1]
        sep = text[key_end:value_start]
        multiline = "\n" in lead
        if not lead and " " in sep:
            lead = " "
        indent = line_indent(text, key_start) if multiline else ""
        value = value_lines(indent) if multiline else value_json
        return text[:value_end] + "," + lead + key_json + sep + value + text[value_end:]
    opening = text.rfind("{", 0, close)
    indent = line_indent(text, opening)
    inner = indent + unit_indent(text)
    if "\n" not in text.strip():
        return text[: opening + 1] + key_json + ": " + value_json + text[close:]
    return text[: opening + 1] + "\n" + inner + key_json + ": " + value_lines(inner) + "\n" + indent + text[close:]


absent = not os.path.exists(path)
text = ""
data = {}
if not absent:
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    try:
        data = json.loads(text)
    except ValueError:
        finding(name + " is not JSON")
if not isinstance(data, dict):
    finding(name + " is not a JSON object")
env = data.get("env", {})
if not isinstance(env, dict):
    finding("env in " + name + " is not an object")

value = env.get("KAIZEN_HOME")
if absent:
    state = "missing: no settings file"
elif "env" not in data:
    state = "missing: no env"
elif "KAIZEN_HOME" not in env:
    state = "missing: no KAIZEN_HOME"
elif value == hpath:
    state = "in step"
elif isinstance(value, str) and value and real(value) == real(root):
    state = "differs: the home's root in another form"
else:
    state = "differs: another root"

if mode == "check":
    print(state)
    sys.exit(0 if state == "in step" else 1)

entry = json.dumps(hpath, ensure_ascii=False)
old_span = None
if state == "in step":
    out = text
elif absent:
    out = json.dumps({"env": {"KAIZEN_HOME": hpath}}, indent=2, ensure_ascii=False) + "\n"
else:
    top = skip(text, 0)
    top_members, top_close = members(text, top)
    env_member = [m for m in top_members if m[0] == "env"]
    if env_member:
        env_members, env_close = members(text, env_member[-1][2])
        held = [m for m in env_members if m[0] == "KAIZEN_HOME"]
        if held:
            old_span = (held[-1][2], held[-1][3])
            out = text[: old_span[0]] + entry + text[old_span[1] :]
        else:
            out = add_member(text, env_members, env_close, '"KAIZEN_HOME"', entry, lambda indent: entry)
    else:
        unit = unit_indent(text)
        out = add_member(
            text,
            top_members,
            top_close,
            '"env"',
            '{"KAIZEN_HOME": ' + entry + "}",
            lambda indent: "{\n" + indent + unit + '"KAIZEN_HOME": ' + entry + "\n" + indent + "}",
        )
    want = json.loads(text)
    want.setdefault("env", {})["KAIZEN_HOME"] = hpath
    try:
        if json.loads(out) != want:
            raise ValueError
    except ValueError:
        print("kaizen-home.sh: could not edit the KAIZEN_HOME entry in " + name + "; nothing written", file=sys.stderr)
        sys.exit(2)

if mode == "diff":
    if absent:
        sys.stdout.write(out)
        sys.exit(0)
    old, new = text, out
    if state == "differs: another root":
        mask = '"<another root>"'
        old = old[: old_span[0]] + mask + old[old_span[1] :]
        if isinstance(value, str) and value:
            for hide in {json.dumps(value, ensure_ascii=False), json.dumps(value)}:
                old, new = old.replace(hide, mask), new.replace(hide, mask)
    if not old.endswith("\n"):
        old += "\n"
    if not new.endswith("\n"):
        new += "\n"
    lines = difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), name, name + " (proposed)"
    )
    sys.stdout.write("".join(lines))
    sys.exit(0)
if state == "in step":
    print("in step: " + name)
    sys.exit(0)
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8", newline="") as f:
    f.write(out)
print("written: " + name)
PY
