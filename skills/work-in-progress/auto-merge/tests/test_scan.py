import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "scan.sh")
FILES = [
    ".github/workflows/ci.yml",
    "README.md",
    "docs/guide.md",
    "notes/a.md",
    "notes/b.png",
    "scripts/check.sh",
    "src/app.py",
    "src/README.md",
]


class ScanScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = os.path.join(self._tmp.name, "home")
        self.checkout = os.path.join(self._tmp.name, "example")
        os.makedirs(os.path.join(self.home, "projects"))
        for name in FILES:
            path = os.path.join(self.checkout, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write("x\n")
        subprocess.run(["git", "init", "-q", self.checkout], check=True)
        subprocess.run(["git", "-C", self.checkout, "add", "-A"], check=True)
        self.page = os.path.join(self.home, "projects", "example.md")

    def write_page(self, extra=""):
        with open(self.page, "w") as f:
            f.write(f"---\npath: {self.checkout}\ngithub: example-owner/example\npublic: true\n{extra}---\n# example\n")

    def read_page(self):
        with open(self.page) as f:
            return f.read()

    def run_scan(self, *args):
        return subprocess.run(
            ["sh", SCRIPT, *args], cwd=self.home, capture_output=True, text=True
        )

    def test_a_page_without_code_paths_gets_a_draft_and_paths_sorted_by_it(self):
        self.write_page()

        result = self.run_scan("check", "projects/example.md")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stdout,
            "code_paths: missing\n"
            "kept: .github/ (code and scripts)\n"
            "dropped: docs/ (docs and agent files)\n"
            "dropped: notes/ (docs and agent files)\n"
            "kept: scripts/ (code and scripts)\n"
            "kept: src/ (code and scripts)\n"
            "draft: code_paths: .github/, scripts/, src/\n"
            "sorted by: the draft\n"
            "docs only: README.md (1 file)\n"
            "docs only: docs/ (1 file)\n"
            "docs only: notes/ (2 files)\n"
            "everything else: .github/ (1 file)\n"
            "everything else: scripts/ (1 file)\n"
            "everything else: src/ (2 files)\n",
        )

    def test_a_page_with_code_paths_is_sorted_by_it_and_a_split_folder_shows_both_parts(self):
        self.write_page("code_paths: src/*.py, scripts/\n")

        result = self.run_scan("check", "projects/example.md")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "code_paths: set: src/*.py, scripts/\n"
            "sorted by: the page\n"
            "docs only: .github/ (1 file)\n"
            "docs only: README.md (1 file)\n"
            "docs only: docs/ (1 file)\n"
            "docs only: notes/ (2 files)\n"
            "docs only: src/ (1 of 2 files)\n"
            "everything else: scripts/ (1 file)\n"
            "everything else: src/ (1 of 2 files)\n",
        )

    def test_write_inserts_the_draft_before_the_closing_marker(self):
        self.write_page()

        result = self.run_scan("write", "projects/example.md")

        self.assertEqual(result.stdout, "written: projects/example.md\n")
        self.assertEqual(
            self.read_page(),
            f"---\npath: {self.checkout}\ngithub: example-owner/example\npublic: true\n"
            "code_paths: .github/, scripts/, src/\n---\n# example\n",
        )

    def test_write_takes_the_line_the_user_confirmed(self):
        self.write_page()

        self.run_scan("write", "projects/example.md", "code_paths: src/, pyproject.toml")

        self.assertIn("\ncode_paths: src/, pyproject.toml\n---\n", self.read_page())

    def test_write_refuses_an_entry_climbing_out_of_the_repo_even_with_blanks_after_it(self):
        self.write_page()
        before = self.read_page()

        result = self.run_scan("write", "projects/example.md", "code_paths: src/.. , docs/")

        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("code_paths entries are relative to the repo's root", result.stderr)
        self.assertEqual(self.read_page(), before)

    def test_print_shows_the_draft_and_writes_nothing(self):
        self.write_page()
        before = self.read_page()

        result = self.run_scan("print", "projects/example.md")

        self.assertIn("\ncode_paths: .github/, scripts/, src/\n---\n", result.stdout)
        self.assertEqual(self.read_page(), before)

    def test_an_existing_code_paths_is_never_rewritten(self):
        self.write_page("code_paths: lib/\n")
        before = self.read_page()

        result = self.run_scan("write", "projects/example.md", "code_paths: src/")

        self.assertEqual(result.stdout, "in step: projects/example.md\n")
        self.assertEqual(self.read_page(), before)

    def test_a_checkout_with_no_code_folder_drafts_the_empty_list(self):
        subprocess.run(
            ["git", "-C", self.checkout, "rm", "-q", "--cached", "-r", ".github", "scripts", "src"],
            check=True,
        )
        self.write_page()

        result = self.run_scan("check", "projects/example.md")

        self.assertIn("draft: code_paths: ,\n", result.stdout)
        self.assertIn("docs only: README.md (1 file)\n", result.stdout)
        self.assertNotIn("everything else", result.stdout)

    def test_a_path_that_is_no_checkout_root_is_a_finding(self):
        self.checkout = os.path.join(self.checkout, "src")
        self.write_page()

        result = self.run_scan("check", "projects/example.md")

        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stdout.startswith("finding: "), result.stdout)
        self.assertIn("is not a git checkout's root", result.stdout)

    def test_a_folder_with_a_non_ascii_name_is_named_as_it_is(self):
        os.makedirs(os.path.join(self.checkout, "caf\u00e9"))
        with open(os.path.join(self.checkout, "caf\u00e9", "a.py"), "w") as f:
            f.write("x\n")
        subprocess.run(["git", "-C", self.checkout, "add", "-A"], check=True)
        self.write_page()

        result = self.run_scan("check", "projects/example.md")

        self.assertIn("kept: caf\u00e9/ (code and scripts)\n", result.stdout)


if __name__ == "__main__":
    unittest.main()
