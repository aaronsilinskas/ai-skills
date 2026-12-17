import os
import stat
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "pr.sh")
LINE = (
    '- **Auto-merge.** After opening a PR in a project named here, call the Skill tool with'
    ' "auto-merge" for its PR mode. Levels that may auto-merge: {}.\n'
)
PAGE = "---\npath: ~/<dir>/example\ngithub: example-owner/example\npublic: true\ncode_paths: src/\n---\n"

# A stand-in for gh: it logs each call, and answers the calls pr.sh makes as
# gh does: `pr diff --name-only` with one path per line (the new path only for
# a rename), `pr diff` with the patch, `repo view --jq` with the default merge
# method, and `pr merge` with nothing.
STUB_GH = """#!/bin/sh
printf '%s\\n' "$*" >>"$STUB_DIR/calls"
case "$1 $2" in
"pr diff") case "$*" in *--name-only*) cat "$STUB_DIR/paths" ;; *) cat "$STUB_DIR/patch" ;; esac ;;
"repo view") cat "$STUB_DIR/method" ;;
"pr merge") [ ! -f "$STUB_DIR/merge-fails" ] || { echo "auto-merge is not allowed for this repository" >&2; exit 1; } ;;
*) echo "stub gh: unexpected call: $*" >&2; exit 1 ;;
esac
"""


class PrScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = os.path.join(self._tmp.name, "home")
        self.stub = os.path.join(self._tmp.name, "stub")
        os.makedirs(os.path.join(self.home, "projects"))
        os.makedirs(self.stub)
        gh = os.path.join(self.stub, "gh")
        with open(gh, "w") as f:
            f.write(STUB_GH)
        os.chmod(gh, os.stat(gh).st_mode | stat.S_IEXEC)
        self.write(os.path.join(self.home, "projects", "example.md"), PAGE)
        self.write(os.path.join(self.stub, "method"), "MERGE\n")
        self.write(os.path.join(self.stub, "patch"), "")

    def write(self, path, text):
        with open(path, "w") as f:
            f.write(text)

    def calls(self):
        path = os.path.join(self.stub, "calls")
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return f.read().splitlines()

    def run_pr(self, allowed, paths):
        self.write(os.path.join(self.home, "AGENTS.md"), "# Agent notes\n\n" + LINE.format(allowed))
        self.write(os.path.join(self.stub, "paths"), "".join(p + "\n" for p in paths))
        env = dict(os.environ, PATH=self.stub + os.pathsep + os.environ["PATH"], STUB_DIR=self.stub)
        return subprocess.run(
            ["sh", SCRIPT, "projects/example.md", "42"],
            cwd=self.home,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_an_allowed_level_turns_on_auto_merge_with_the_repo_default_method(self):
        result = self.run_pr("example: docs only", ["README.md"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "level: docs only\n"
            "set by: no changed path is under code_paths\n"
            "allowed: docs only\n"
            "outcome: auto-merge turned on, with --merge\n",
        )
        self.assertIn("pr merge 42 -R example-owner/example --auto --merge", self.calls())

    def merge_calls(self):
        return [c for c in self.calls() if c.startswith("pr merge")]

    def test_a_level_not_allowed_reports_it_and_changes_nothing(self):
        result = self.run_pr("example: docs only", ["README.md", "src/app.py"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "level: everything else\n"
            "set by: src/app.py (under code_paths entry src/)\n"
            "allowed: docs only\n"
            "outcome: not merged: everything else is not allowed for example\n",
        )
        self.assertEqual(self.merge_calls(), [])

    def test_a_project_not_listed_or_listed_as_none_never_merges(self):
        for allowed in ("alpha: docs only", "example: none"):
            with self.subTest(allowed=allowed):
                result = self.run_pr(allowed, ["README.md"])
                self.assertEqual(
                    result.stdout.splitlines()[-1],
                    "outcome: not merged: docs only is not allowed for example",
                )
        self.assertEqual(self.merge_calls(), [])

    def test_everything_else_merges_only_where_the_line_allows_it(self):
        result = self.run_pr("example: docs only, everything else", ["src/app.py"])

        self.assertEqual(result.stdout.splitlines()[-1], "outcome: auto-merge turned on, with --merge")

    def test_the_method_is_the_repo_default_gh_reports(self):
        self.write(os.path.join(self.stub, "method"), "REBASE\n")

        result = self.run_pr("example: docs only", ["README.md"])

        self.assertEqual(result.stdout.splitlines()[-1], "outcome: auto-merge turned on, with --rebase")
        self.assertEqual(self.merge_calls(), ["pr merge 42 -R example-owner/example --auto --rebase"])

    def test_a_failed_merge_call_is_reported_and_exits_1(self):
        self.write(os.path.join(self.stub, "merge-fails"), "")

        result = self.run_pr("example: docs only", ["README.md"])

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.splitlines()[-1], "outcome: not merged: gh pr merge failed")
        self.assertIn("auto-merge is not allowed", result.stderr)

    def test_an_unreadable_auto_merge_line_merges_nothing_and_exits_2(self):
        result = self.run_pr("example: all", ["README.md"])

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout.splitlines()[0], "level: docs only")
        self.assertEqual(
            result.stdout.splitlines()[-1],
            "outcome: not merged: the levels allowed for example could not be read",
        )
        self.assertIn("finding: AGENTS.md's auto-merge line", result.stdout)
        self.assertEqual(self.merge_calls(), [])

    def test_a_rename_out_of_code_paths_counts_its_old_path(self):
        self.write(
            os.path.join(self.stub, "patch"),
            "diff --git a/src/app.py b/docs/app.py\nsimilarity index 100%\n"
            "rename from src/app.py\nrename to docs/app.py\n",
        )

        result = self.run_pr("example: docs only", ["docs/app.py"])

        self.assertEqual(result.stdout.splitlines()[0], "level: everything else")
        self.assertEqual(self.merge_calls(), [])

    def test_a_pr_with_no_changed_path_still_ends_on_an_outcome(self):
        result = self.run_pr("example: docs only", [])

        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            result.stdout, "outcome: not merged: the PR's level could not be set\n"
        )
        self.assertEqual(self.merge_calls(), [])

    def test_a_pr_argument_that_is_no_number_is_refused_before_any_gh_call(self):
        self.write(os.path.join(self.home, "AGENTS.md"), LINE.format("example: docs only"))
        env = dict(os.environ, PATH=self.stub + os.pathsep + os.environ["PATH"], STUB_DIR=self.stub)

        result = subprocess.run(
            ["sh", SCRIPT, "projects/example.md", "--admin"],
            cwd=self.home, env=env, capture_output=True, text=True,
        )

        self.assertEqual((result.returncode, result.stdout), (2, "outcome: not merged: not a PR number: --admin\n"))
        self.assertEqual(self.calls(), [])


if __name__ == "__main__":
    unittest.main()
