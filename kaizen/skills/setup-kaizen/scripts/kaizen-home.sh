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
# naming another root shows as "<another root>" in it. write writes the draft
# in place, through any link, and prints `written:` or `in step:`. Both change
# only that entry and keep every other key and entry in order, in the file's
# own indent; an absent file is created with a two-space indent and a trailing
# newline.
#
# A file that is not a JSON object, or whose env is not an object, is a
# finding: every mode prints a `finding:` line, writes nothing and exits 2.
# Needs python3, standard library only.

if [ "$#" -ne 1 ]; then
  echo "usage: kaizen-home.sh check|diff|write" >&2
  exit 2
fi
case $1 in check | diff | write) ;; *)
  echo "kaizen-home.sh: unknown mode: $1" >&2
  exit 2
  ;;
esac
if ! command -v python3 >/dev/null 2>&1; then
  echo "kaizen-home.sh: python3 not found" >&2
  exit 2
fi
root=$(git rev-parse --show-toplevel) || exit 2
case "$root/" in "$HOME"/*) hpath="~${root#"$HOME"}" ;; *) hpath=$root ;; esac

MODE=$1 ROOT=$root HPATH=$hpath python3 - <<'PY'
import difflib, json, os, re, sys

mode, root, hpath = os.environ["MODE"], os.environ["ROOT"], os.environ["HPATH"]
name = ".claude/settings.json"
path = os.path.join(root, name)


def finding(why):
    print("finding: " + why)
    sys.exit(2)


def real(p):
    if p == "~" or p.startswith("~/"):
        p = os.environ["HOME"] + p[1:]
    return os.path.realpath(p)


absent = not os.path.exists(path)
text = ""
data = {}
if not absent:
    with open(path, encoding="utf-8") as f:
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

if state == "in step":
    out = text
else:
    env["KAIZEN_HOME"] = hpath
    data["env"] = env
    indent = "  "
    m = re.search(r"^([ \t]+)\S", text, re.M)
    if m:
        indent = m.group(1)
    out = json.dumps(data, indent=indent, ensure_ascii=False) + "\n"

if mode == "diff":
    if absent:
        sys.stdout.write(out)
        sys.exit(0)
    old, new = text, out
    if state == "differs: another root":
        mask = '"<another root>"'
        old = re.sub(r'("KAIZEN_HOME"\s*:\s*)("(?:[^"\\]|\\.)*"|[^,}\s]+)', lambda m: m.group(1) + mask, old)
        for hide in (json.dumps(value, ensure_ascii=False), json.dumps(value)):
            old, new = old.replace(hide, mask), new.replace(hide, mask)
    if not old.endswith("\n"):
        old += "\n"
    lines = difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), name, name + " (proposed)"
    )
    sys.stdout.write("".join(lines))
    sys.exit(0)
if state == "in step":
    print("in step: " + name)
    sys.exit(0)
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    f.write(out)
print("written: " + name)
PY
