"""The hook against the previous round's hook, on ``hook_corpus``, and on seeded respellings.

The fixture leaks everywhere a check looks: ``proto`` has a leak committed, staged and in its
working tree, and ``site`` has one committed, with remotes that push to ``owner/proto``. So a
command the hook lets through either sends nothing or slipped past a check.
"""

import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from hook_corpus import CORPUS, FIXED
from leak_home import SCRIPTS, TILDE
from test_hook import LEAK, HookTest

BASELINE = "a87f5c3"
"""The commit holding the previous round's hook; move it to the last round's merge each round."""

FUZZ_SEED, FUZZ_ROUNDS = 396, 2
TOKEN = re.compile(r"""(?:'[^']*'|"[^"]*"|\S)+""")
BARE = re.compile(r"[\w./:@%+,=-]+")


def baseline_scripts(folder: Path) -> Path | None:
    """The scripts at ``BASELINE``, written to *folder*, or ``None`` when git can't show them."""
    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(SCRIPTS), *args], capture_output=True, text=True)

    prefix = git("rev-parse", "--show-prefix").stdout.strip()
    listing = git("ls-tree", "--name-only", f"{BASELINE}:{prefix}")
    if not prefix or listing.returncode != 0:
        return None
    for name in listing.stdout.split():
        (folder / name).write_text(git("show", f"{BASELINE}:{prefix}{name}").stdout)
    return folder / "hook.py"


def respell(command: str, rng: random.Random) -> str:
    """*command* with one respelling a shell reads the same: spacing, quoting, ``--opt=value``,
    flag order or an environment prefix."""
    tokens = TOKEN.findall(command)
    kind = rng.choice(("space", "quote", "equals", "order", "env"))
    if kind == "quote":
        bare = [n for n, t in enumerate(tokens) if BARE.fullmatch(t) and t[0] not in "=~"]
        if bare:
            n = rng.choice(bare)
            tokens[n] = rng.choice(("'{}'", '"{}"', "{}''")).format(tokens[n])
    elif kind == "equals":
        pairs = [n for n, t in enumerate(tokens[:-1])
                 if t.startswith("--") and "=" not in t and tokens[n + 1][0] not in "=~"]
        if pairs:
            n = rng.choice(pairs)
            tokens[n : n + 2] = [f"{tokens[n]}={tokens[n + 1]}"]
    elif kind == "order":
        flags = [n for n, t in enumerate(tokens[:-1])
                 if all(u.startswith("-") for u in [t, *tokens[n + 1 : n + 3]])]  # no value moves away
        if flags:
            n = rng.choice(flags)
            tokens[n], tokens[n + 1] = tokens[n + 1], tokens[n]
    elif kind == "env":
        return rng.choice(("LC_ALL=C ", "PAGER=cat ", "env ")) + " ".join(tokens)
    gaps = [rng.choice((" ", "  ", "\t")) if kind == "space" else " " for _ in tokens]
    return "".join(gap + token for gap, token in zip(["", *gaps[1:]], tokens))


class LeakyWorldTest(HookTest):
    """``HookTest`` with a leak wherever a check looks, and both hooks to run."""

    def setUp(self) -> None:
        super().setUp()
        self.stage(self.proto, LEAK, "committed.md")
        self.git(self.proto, "commit", "-q", "-m", "leak")
        self.stage(self.proto, LEAK, "staged.md")
        (self.proto / "notes.md").write_text(LEAK + "\n")
        self.stage(self.site, LEAK)
        self.git(self.site, "commit", "-q", "-m", "leak")
        self.git(self.site, "remote", "add", "pub", "git@github.com:owner/proto.git")
        self.git(self.site, "remote", "add", "two", str(self.tmp / "two.git"))
        self.git(self.site, "config", "--add", "remote.two.url", "git@github.com:owner/proto.git")
        self.git(self.site, "remote", "add", "alias", "git@gh-alias:owner/proto.git")
        (self.tmp / "body.md").write_text(LEAK + "\n")
        (self.tmp / "clean.md").write_text("Why.\n")
        baseline = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, baseline)
        self.baseline = baseline_scripts(baseline)

    def fill(self, template: str) -> str:
        for key, value in (("<P>", self.proto), ("<S>", self.site), ("<T>", self.tmp), ("<LEAK>", LEAK),
                           ("<BODY>", self.tmp / "body.md"), ("<CLEAN>", self.tmp / "clean.md"),
                           ("<TILDE>", TILDE)):
            template = template.replace(key, str(value))
        return template

    def blocks(self, hook: Path, commands: list[str]) -> list[bool]:
        """Whether *hook* blocks each of *commands*, run in parallel."""
        def one(command: str) -> bool:
            data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.tmp)}
            result = subprocess.run([sys.executable, "-I", str(hook)], input=json.dumps(data), capture_output=True,
                                    text=True, cwd=self.home, env=self.env(LEAK_CHECK_HOME="",
                                                                           CLAUDE_PROJECT_DIR=str(self.home)))
            self.assertIn(result.returncode, (0, 2), result.stderr)
            return result.returncode == 2

        with ThreadPoolExecutor(8) as pool:
            return list(pool.map(one, commands))


class DifferentialTest(LeakyWorldTest):
    def test_no_command_the_previous_hook_blocked_passes_unless_listed_as_a_fixed_false_block(self):
        if self.baseline is None:
            self.skipTest(f"git can't show the hook at {BASELINE}")
        commands = [self.fill(template) for template in CORPUS]

        old, new = self.blocks(self.baseline, commands), self.blocks(SCRIPTS / "hook.py", commands)

        opened = [t for t, was, now in zip(CORPUS, old, new) if was and not now and t not in FIXED]
        self.assertEqual(opened, [], "the new hook passes commands the previous one blocked")
        unfixed = [t for t, was, now in zip(CORPUS, old, new) if t in FIXED and (now or not was)]
        self.assertEqual(unfixed, [], "a FIXED command is not a false block the new hook fixes")

    def test_the_corpus_lists_each_command_once_and_fixed_names_only_corpus_commands(self):
        self.assertEqual(len(CORPUS), len(set(CORPUS)))
        self.assertLessEqual(FIXED, set(CORPUS))


class FuzzTest(LeakyWorldTest):
    def test_a_respelled_blocked_command_stays_blocked(self):
        rng = random.Random(FUZZ_SEED)
        blocked = [t for t, now in zip(CORPUS, self.blocks(SCRIPTS / "hook.py", [self.fill(t) for t in CORPUS]))
                   if now and "\n" not in t and t not in FIXED]
        variants = sorted({respell(t, rng) for t in blocked for _ in range(FUZZ_ROUNDS)} - set(blocked))

        passed = [v for v, now in zip(variants, self.blocks(SCRIPTS / "hook.py", [self.fill(v) for v in variants]))
                  if not now]

        self.assertEqual(passed, [], "a respelling passes that its original blocked")


if __name__ == "__main__":
    unittest.main()
