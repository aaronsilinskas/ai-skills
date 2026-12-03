#!/bin/sh
# Reads and writes this skill's Workflow labels section, run from the home's
# root: the workflow labels in the home's GitHub repo and
# docs/agents/workflow-labels.md, or, with --project, in a registered
# project's GitHub repo.
#
# The label set is seeds/workflow-labels.json with the triage roles renamed as
# docs/agents/triage-labels.md says: the row whose first cell holds a role's
# default name in backticks gives the home's name in its second cell, its
# backticks and spaces stripped. Without that file, or a row, the seed's name
# stands. Colours and descriptions always come from the seed.
#
# Usage: sh labels.sh [-R <owner/repo>] [--check | --print | --create-only]
#        sh labels.sh --project <folder> -R <owner/repo>
#                     [--check | --print | --create-only]
#        sh labels.sh --doc [--check | --print | --replace]
#
# Labels, read with gh label list; names match ignoring letter case, colours
# compare lowercased. -R names the repo, which defaults to gh repo view's.
# --project names a registered project's folder, a leading ~ expanded, whose
# docs/agents/triage-labels.md gives the triage names in place of the home's;
# it needs -R, the project's repo, and never writes a file. A folder that is
# not a directory prints "labels.sh: no folder: <folder>" on stderr and exits 1.
#   --check        "missing: <name>" for each label to create, then
#                  "differs: <name>" for each whose colour or description is
#                  not the seed's; "ok" when there are none
#   --print        the preview: a Markdown table of those labels, then each
#                  gh label create and gh label edit as it will run; "ok" when
#                  there are none
#   (no flag)      runs those commands, gh label create without --force, then
#                  one more gh label list to verify them; prints "created:",
#                  "updated:", "failed:" (with gh's message) or
#                  "not verified:" per label, then "verified: <n> of <m>
#                  labels", <n> matching the seed in that list of the <m> it
#                  ran; or "already held: the workflow labels" when there was
#                  nothing to run; exits 1 when any failed or is not verified
#   --create-only  as no flag, without the edits
#
# Doc: the draft is seeds/workflow-labels.md with each renamed role's
# backticked name replaced by the home's and the table's columns padded again
# to fit, as a Markdown formatter pads them.
#   --doc --check  "absent", "in step" (equal to the draft) or "differs"
#   --doc --print  the draft, so `sh labels.sh --doc --print | diff -u
#                  docs/agents/workflow-labels.md -` is the proposal's diff
#   --doc          creates docs/agents/workflow-labels.md holding the draft;
#                  prints "wrote: <file>" or "already held: <file>", or, when
#                  the file is there with other content, "changed since read:
#                  <file>", writes nothing and exits 1
#   --doc --replace
#                  writes the draft over a file that differs, the confirmed
#                  answer to --doc --check's "differs"; prints as --doc
#
# For tests, SETUP_HOME_LABELS_JSON names a file holding gh label list's JSON,
# read in place of the repo's labels, with -R required; the writes refuse to
# run with it set.
# Needs python3, standard library only.

if ! command -v python3 >/dev/null 2>&1; then
  echo "labels.sh: python3 not found" >&2
  exit 2
fi
seeds="$(cd "$(dirname "$0")/../seeds" && pwd)" || exit 1

python3 - "$seeds" "$@" <<'PY'
import json, os, re, subprocess, sys

SEEDS = sys.argv[1]
TRIAGE = "docs/agents/triage-labels.md"
DOC = "docs/agents/workflow-labels.md"
ROLES = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix")
FIXTURE = os.environ.get("SETUP_HOME_LABELS_JSON")
USAGE = (
    "usage: sh labels.sh [-R <owner/repo>] [--check | --print | --create-only]\n"
    "       sh labels.sh --project <folder> -R <owner/repo> [--check | --print | --create-only]\n"
    "       sh labels.sh --doc [--check | --print | --replace]"
)


def usage():
    print(USAGE, file=sys.stderr)
    sys.exit(2)


args = sys.argv[2:]
repo, project, doc, mode = None, None, False, "write"
while args:
    a = args.pop(0)
    if a == "-R" and args and repo is None:
        repo = args.pop(0)
    elif a == "--project" and args and project is None:
        project = args.pop(0)
    elif a == "--doc" and not doc:
        doc = True
    elif a in ("--check", "--print", "--create-only", "--replace") and mode == "write":
        mode = a[2:]
    else:
        usage()
if doc and (repo or mode == "create-only"):
    usage()
if not doc and mode == "replace":
    usage()
if project is not None:
    if doc or repo is None:
        usage()
    folder = os.path.expanduser(project) if project.startswith("~") else project
    if not os.path.isdir(folder):
        print("labels.sh: no folder: " + project, file=sys.stderr)
        sys.exit(1)
    TRIAGE = os.path.join(folder, TRIAGE)


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def renames():
    """Each triage role the home renames, mapped to its name there."""
    names = {}
    if not os.path.isfile(TRIAGE):
        return names
    for line in read(TRIAGE).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|") or len(cells) < 2:
            continue
        for role in ROLES:
            if role not in names and f"`{role}`" in cells[0]:
                name = cells[1].replace("`", "").strip()
                if name:
                    names[role] = name
    return {role: name for role, name in names.items() if name != role}


RENAMES = renames()


def aligned(lines):
    """A Markdown table's lines with each column padded to its widest cell."""
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    rule = [set(c) <= set("-:") for c in rows[1]] if len(rows) > 1 else []
    widths = [max(len(r[i]) for j, r in enumerate(rows) if j != 1) for i in range(len(rows[0]))]
    out = []
    for j, r in enumerate(rows):
        if j == 1 and all(rule):
            out.append("| " + " | ".join("-" * w for w in widths) + " |")
        else:
            out.append("| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |")
    return out


def realigned(text):
    """text with every table's columns padded again, as after a rename."""
    lines, out, table = text.split("\n"), [], []
    for l in lines + [None]:
        if l is not None and l.startswith("|"):
            table.append(l)
            continue
        if table:
            out += aligned(table)
            table = []
        if l is not None:
            out.append(l)
    return "\n".join(out)

if doc:
    text = read(os.path.join(SEEDS, "workflow-labels.md"))
    if RENAMES:
        pattern = "`(" + "|".join(re.escape(r) for r in RENAMES) + ")`"
        text = realigned(re.sub(pattern, lambda m: "`" + RENAMES[m.group(1)] + "`", text))
    held = read(DOC) if os.path.isfile(DOC) else None
    if mode == "check":
        print("absent" if held is None else "in step" if held == text else "differs")
    elif mode == "print":
        sys.stdout.write(text)
    elif held == text:
        print("already held: " + DOC)
    elif held is not None and mode != "replace":
        print("changed since read: " + DOC)
        sys.exit(1)
    else:
        os.makedirs(os.path.dirname(DOC), exist_ok=True)
        try:
            with open(DOC, "w" if held is not None else "x", encoding="utf-8", newline="") as f:
                f.write(text)
        except FileExistsError:
            print("changed since read: " + DOC)
            sys.exit(1)
        print("wrote: " + DOC)
    sys.exit(0)


def gh(*argv):
    r = subprocess.run(["gh", *argv], capture_output=True, text=True)
    return r.returncode, r.stdout, (r.stderr or r.stdout).strip()


if FIXTURE and mode in ("write", "create-only"):
    print("labels.sh: SETUP_HOME_LABELS_JSON is for reads only; unset it to write", file=sys.stderr)
    sys.exit(2)
if FIXTURE and repo is None:
    print("labels.sh: SETUP_HOME_LABELS_JSON needs -R <owner/repo>", file=sys.stderr)
    sys.exit(2)
if repo is None:
    code, out, err = gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner")
    if code != 0 or not out.strip():
        print("labels.sh: gh repo view failed: " + err, file=sys.stderr)
        sys.exit(1)
    repo = out.strip()


def repo_labels():
    if FIXTURE:
        text = read(FIXTURE)
    else:
        code, text, err = gh("label", "list", "-R", repo, "--limit", "1000", "--json", "name,color,description")
        if code != 0:
            print("labels.sh: gh label list failed: " + err, file=sys.stderr)
            sys.exit(1)
    return {l["name"].lower(): l for l in json.loads(text)}


seed = json.loads(read(os.path.join(SEEDS, "workflow-labels.json")))
wanted = [dict(l, name=RENAMES.get(l["name"], l["name"])) for l in seed]


def matches(cur, l):
    return cur["color"].lower() == l["color"].lower() and (cur.get("description") or "") == l["description"]


def compare(current):
    """The labels to create, then those to update, each with its current label."""
    missing, differs = [], []
    for l in wanted:
        cur = current.get(l["name"].lower())
        if cur is None:
            missing.append((l, None))
        elif not matches(cur, l):
            differs.append((l, cur))
    return missing, differs


def quoted(s):
    return '"' + re.sub(r'(["\\$`])', r"\\\1", s) + '"'


def word(s):
    return s if re.fullmatch(r"[A-Za-z0-9_.:/@%+,=-]+", s) else quoted(s)


def command(verb, l):
    return f"gh label {verb} {word(l['name'])} -R {word(repo)} --color {l['color']} --description {quoted(l['description'])}"


missing, differs = compare(repo_labels())

if mode == "check":
    for l, _ in missing:
        print("missing: " + l["name"])
    for l, _ in differs:
        print("differs: " + l["name"])
    if not missing and not differs:
        print("ok")
    sys.exit(0)

if mode == "print":
    if not missing and not differs:
        print("ok")
        sys.exit(0)

    def cell(s):
        return s.replace("|", "\\|")

    print("| Label | Change | Current colour | Seed colour | Current description | Seed description |")
    print("| ----- | ------ | -------------- | ----------- | ------------------- | ---------------- |")
    for l, _ in missing:
        print(f"| `{l['name']}` | create | | `{l['color']}` | | {cell(l['description'])} |")
    for l, cur in differs:
        now = cell(cur.get("description") or "") or "(empty)"
        print(f"| `{l['name']}` | update | `{cur['color'].lower()}` | `{l['color']}` | {now} | {cell(l['description'])} |")
    if differs:
        print("\nCurrent colours are shown lowercased, as they are compared.")
    print("\n```sh")
    for l, _ in missing:
        print(command("create", l))
    for l, _ in differs:
        print(command("edit", l))
    print("```")
    sys.exit(0)

if mode == "create-only":
    differs = []
runs = [("create", l) for l, _ in missing] + [("edit", l) for l, _ in differs]
if not runs:
    print("already held: the workflow labels")
    sys.exit(0)

done, bad = [], False
for verb, l in runs:
    code, _, err = gh("label", verb, l["name"], "-R", repo, "--color", l["color"], "--description", l["description"])
    if code == 0:
        done.append((verb, l))
    else:
        bad = True
        print(f"failed: {command(verb, l)}: {err}")

after = repo_labels()
verified = 0
for verb, l in done:
    cur = after.get(l["name"].lower())
    if cur is None:
        why = "not in the repo's labels"
    elif not matches(cur, l):
        why = f"colour {cur['color'].lower()}, description \"{cur.get('description') or ''}\""
    else:
        print(("created: " if verb == "create" else "updated: ") + l["name"])
        verified += 1
        continue
    bad = True
    print(f"not verified: {l['name']}: {why}")
print(f"verified: {verified} of {len(runs)} labels")
sys.exit(1 if bad else 0)
PY
