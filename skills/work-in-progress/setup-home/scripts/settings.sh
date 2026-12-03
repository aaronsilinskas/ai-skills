#!/bin/sh
# Reads and edits .claude/settings.json in the current directory, the home's
# root: this skill's Folder access and git stash deny rule parts.
#
# Usage: sh settings.sh [--print] <command> [<value>...]
#
# Reads print one line per finding, and the one line "ok" when the part is in
# step:
#   shape             "absent", "ok", or "finding: <what is wrong>"
#   deny <entry>...   "missing: <entry>" for each entry permissions.deny lacks
#   dirs <folder>...  "missing: <folder>" for each registered folder no
#                     permissions.additionalDirectories entry names, and
#                     "extra: <entry>" for each entry naming none of them;
#                     folders compare with a leading ~ expanded and a
#                     trailing / dropped
#
# Edits change only their own entries and keep every other key and entry, in
# order, in the file's own indent; an absent file is created with a two-space
# indent, and when a file turns up as it creates one, it prints
# "changed since read: .claude/settings.json", writes nothing and exits 1.
# Each prints one line per value, saying what it did:
#   add-deny <entry>...     appends each entry permissions.deny lacks
#   add-dir <folder>...     appends each folder no entry names
#   remove-dir <entry>...   removes each entry, as written in the file
# With --print, an edit writes the edited file to stdout and leaves the file
# as it is, so `sh settings.sh --print add-deny ... | diff -u <file> -` is its
# diff.
#
# A file that isn't JSON, or isn't the shape the parts need, is a finding: a
# read or edit prints it and exits 3, and an edit writes nothing.
# Needs python3, standard library only.

if ! command -v python3 >/dev/null 2>&1; then
  echo "settings.sh: python3 not found" >&2
  exit 2
fi

python3 - "$(dirname "$0")/lib.sh" "$@" <<'PY'
import json, os, re, subprocess, sys

FILE = ".claude/settings.json"
EDITS = ("add-deny", "add-dir", "remove-dir")
USAGE = "usage: sh settings.sh [--print] shape | deny | dirs | add-deny | add-dir | remove-dir [<value>...]"

LIB, args = sys.argv[1], sys.argv[2:]
to_stdout = bool(args) and args[0] == "--print"
if to_stdout:
    args = args[1:]
if not args or args[0] not in ("shape", "deny", "dirs") + EDITS or (to_stdout and args[0] not in EDITS):
    print(USAGE, file=sys.stderr)
    sys.exit(2)
command, values = args[0], args[1:]


def folder(entry):
    """The entry as lib.sh's folder prints it: ~ expanded, trailing / dropped."""
    out = subprocess.run(
        ["sh", "-c", '. "$0" && folder "$1"', LIB, entry],
        capture_output=True, text=True, check=True,
    ).stdout
    return out[:-1] if out.endswith("\n") else out


def finding(why):
    print("finding: " + why)
    sys.exit(3)


absent = not os.path.exists(FILE)
text = ""
if not absent:
    with open(FILE, encoding="utf-8") as f:
        text = f.read()
    try:
        data = json.loads(text)
    except ValueError as e:
        finding(f"{FILE} is not JSON ({e})")
else:
    data = {}

if not isinstance(data, dict):
    finding(f"{FILE} is not a JSON object")
perms = data.get("permissions", {})
if not isinstance(perms, dict):
    finding("permissions is not an object")
for key in ("deny", "additionalDirectories"):
    if not isinstance(perms.get(key, []), list):
        finding(f"permissions.{key} is not a list")

if command == "shape":
    print("absent" if absent else "ok")
    sys.exit(0)

deny = perms.get("deny", [])
dirs = perms.get("additionalDirectories", [])
held = {folder(e) for e in dirs if isinstance(e, str)}

if command in ("deny", "dirs"):
    if command == "deny":
        lines = ["missing: " + v for v in values if v not in deny]
    else:
        wanted = {folder(v) for v in values}
        lines = ["missing: " + v for v in values if folder(v) not in held]
        lines += [
            "extra: " + (e if isinstance(e, str) else json.dumps(e))
            for e in dirs
            if not isinstance(e, str) or folder(e) not in wanted
        ]
    print("\n".join(lines) if lines else "ok")
    sys.exit(0)

done, changed = [], False
for v in values:
    if command == "add-deny":
        if v in deny:
            done.append("already held: " + v)
        else:
            deny.append(v)
            changed = True
            done.append("added to permissions.deny: " + v)
    elif command == "add-dir":
        if folder(v) in held:
            done.append("already held: " + v)
        else:
            dirs.append(v)
            held.add(folder(v))
            changed = True
            done.append("added to permissions.additionalDirectories: " + v)
    elif v in dirs:
        dirs[:] = [e for e in dirs if e != v]
        changed = True
        done.append("removed from permissions.additionalDirectories: " + v)
    else:
        done.append("not held: " + v)

if not changed:
    if to_stdout:
        sys.stdout.write(text)
    else:
        print("\n".join(done))
    sys.exit(0)
if command == "add-deny":
    perms["deny"] = deny
else:
    perms["additionalDirectories"] = dirs
data["permissions"] = perms

indent = "  "
m = re.search(r"^([ \t]+)\S", text, re.M)
if m:
    indent = m.group(1)
out = json.dumps(data, indent=indent, ensure_ascii=False) + "\n"

if to_stdout:
    sys.stdout.write(out)
    sys.exit(0)
os.makedirs(os.path.dirname(FILE), exist_ok=True)
if absent:
    try:
        with open(FILE, "x", encoding="utf-8") as f:
            f.write(out)
    except FileExistsError:
        print("changed since read: " + FILE)
        sys.exit(1)
else:
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(out)
    os.replace(tmp, FILE)
print("\n".join(done))
PY
