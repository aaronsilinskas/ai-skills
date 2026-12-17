"""check-key.sh, run whole on fixture homes and fixture project checkouts."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-key.sh"


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class CheckKeyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.home = root / "home"
        self.checkout = root / "widgets"
        for repo in (self.home, self.checkout):
            repo.mkdir()
            git(repo, "init", "-q")
        (self.home / "projects").mkdir()
        self.env = dict(os.environ, HOME=str(root / "user"))

    def track_files(self, files):
        """Tracks each file, path to text, in the project checkout."""
        for name, text in files.items():
            path = self.checkout / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        git(self.checkout, "add", "-A")

    def page(self, extra="", name="widgets"):
        """Writes the project's page, with extra frontmatter lines, and returns its text."""
        text = (
            f"---\npath: {self.checkout}\ngithub: acme/widgets\npublic: false\n"
            f"{extra}---\n# {name}\n\nNotes.\n"
        )
        (self.home / "projects" / f"{name}.md").write_text(text)
        return text

    def run_script(self, *args, stdin=None):
        return subprocess.run(
            ["sh", str(SCRIPT), *args],
            cwd=self.home,
            env=self.env,
            input=stdin,
            capture_output=True,
            text=True,
        )

    def check(self, *args, stdin=None):
        result = self.run_script("--check", *args, stdin=stdin)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_a_lone_check_script_is_the_draft(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"),
            [
                "missing",
                "candidate: bash scripts/check.sh (scripts/check.sh)",
                "draft: check: bash scripts/check.sh",
            ],
        )

    def test_several_candidates_are_listed_with_no_draft(self):
        self.track_files(
            {
                "scripts/check.sh": "echo ok\n",
                "package.json": '{\n  "scripts": {\n    "test": "vitest",\n    "lint": "eslint ."\n  }\n}\n',
                "pnpm-lock.yaml": "",
            }
        )
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"),
            [
                "missing",
                "candidate: bash scripts/check.sh (scripts/check.sh)",
                "candidate: pnpm run test (package.json)",
                "candidate: pnpm run lint (package.json)",
            ],
        )

    def test_no_candidate_drafts_check_none(self):
        self.track_files({"README.md": "# widgets\n", "src/main.c": "int main;\n"})
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"), ["missing", "draft: check: none"]
        )

    def test_workflow_check_steps_are_candidates_and_others_are_not(self):
        ci = (
            "name: CI\n"
            "on: push\n"
            "jobs:\n"
            "  test:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - uses: actions/checkout@v4\n"
            "      - run: uv sync\n"
            "      - run: npm install\n"
            "      - name: Tests\n"
            "        run: |\n"
            "          uv run pytest -q\n"
            "          ./scripts/check.sh\n"
            "      - run: npm test\n"
            "        working-directory: web\n"
            "      - run: make build\n"
        )
        release = (
            "name: Release\n"
            "jobs:\n"
            "  r:\n"
            "    steps:\n"
            "      - run: uv run pytest -q\n"
            "      - run: cargo test\n"
        )
        self.track_files(
            {
                ".github/workflows/ci.yml": ci,
                ".github/workflows/ship.yml": release,
                "scripts/check.sh": "echo ok\n",
            }
        )
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"),
            [
                "missing",
                "candidate: bash scripts/check.sh (scripts/check.sh, .github/workflows/ci.yml)",
                "candidate: uv run pytest -q (.github/workflows/ci.yml)",
            ],
        )

    def test_makefile_justfile_and_pytest_targets_are_candidates(self):
        self.track_files(
            {
                "Makefile": "build:\n\tcc main.c\ntest: build\n\t./run\n",
                "justfile": "lint:\n    ruff check\n",
                "pyproject.toml": "[project]\nname = 'w'\n\n[tool.pytest.ini_options]\n",
                "uv.lock": "",
            }
        )
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"),
            [
                "missing",
                "candidate: make test (Makefile)",
                "candidate: just lint (justfile)",
                "candidate: uv run pytest (pyproject.toml)",
            ],
        )

    def test_an_existing_check_is_never_rewritten(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        text = self.page("check: make all\n")
        self.assertEqual(self.check("projects/widgets.md"), ["set: make all"])
        for args in ((), ("npm test",)):
            result = self.run_script("projects/widgets.md", *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "already held: projects/widgets.md\n")
        self.assertEqual((self.home / "projects/widgets.md").read_text(), text)

    def test_a_quoted_check_is_read_as_the_page_parser_reads_it(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        self.page('check: "make all"\n')
        self.assertEqual(self.check("projects/widgets.md"), ["set: make all"])

    def test_check_none_on_a_page_is_held(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        self.page("check: none\n")
        self.assertEqual(self.check("projects/widgets.md"), ["set: none"])

    def test_the_write_inserts_the_draft_as_print_shows_it(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        self.page("code_paths: src/\n")
        expected = (
            f"---\npath: {self.checkout}\ngithub: acme/widgets\npublic: false\n"
            "code_paths: src/\ncheck: bash scripts/check.sh\n---\n# widgets\n\nNotes.\n"
        )
        printed = self.run_script("--print", "projects/widgets.md")
        self.assertEqual(printed.stdout, expected)
        written = self.run_script("projects/widgets.md")
        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertEqual(
            written.stdout,
            "wrote: check: bash scripts/check.sh in projects/widgets.md\n",
        )
        self.assertEqual((self.home / "projects/widgets.md").read_text(), expected)
        self.assertEqual(
            self.check("projects/widgets.md"), ["set: bash scripts/check.sh"]
        )

    def test_several_candidates_write_only_the_command_given(self):
        self.track_files({"scripts/check.sh": "echo ok\n", "Makefile": "test:\n\t./t\n"})
        text = self.page()
        refused = self.run_script("projects/widgets.md")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("several candidates", refused.stderr)
        self.assertEqual((self.home / "projects/widgets.md").read_text(), text)
        written = self.run_script("projects/widgets.md", "make test")
        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertIn("check: make test\n---\n", (self.home / "projects/widgets.md").read_text())

    def test_a_boolean_or_empty_command_is_refused(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        text = self.page()
        for command in ("true", "false", " ", '"true"', "''", "make\ntest"):
            result = self.run_script("projects/widgets.md", command)
            self.assertEqual(result.returncode, 2, command)
        self.assertEqual((self.home / "projects/widgets.md").read_text(), text)

    def test_a_proposed_page_on_stdin_gets_the_same_detection(self):
        self.track_files({"scripts/check.sh": "echo ok\n"})
        page = f"---\npath: {self.checkout}\ngithub: acme/widgets\npublic: false\n---\n# widgets\n"
        self.assertEqual(
            self.check("-", stdin=page),
            [
                "missing",
                "candidate: bash scripts/check.sh (scripts/check.sh)",
                "draft: check: bash scripts/check.sh",
            ],
        )
        printed = self.run_script("--print", "-", stdin=page)
        self.assertEqual(
            printed.stdout,
            page.replace("---\n# widgets", "check: bash scripts/check.sh\n---\n# widgets"),
        )

    def test_a_path_that_is_no_checkout_root_is_a_finding(self):
        self.track_files({"sub/scripts/check.sh": "echo ok\n"})
        page = self.page().replace(str(self.checkout), str(self.checkout / "sub"))
        (self.home / "projects/widgets.md").write_text(page)
        lines = self.check("projects/widgets.md")
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("finding: projects/widgets.md names "), lines)
        result = self.run_script("projects/widgets.md")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.home / "projects/widgets.md").read_text(), page)

    def test_an_unreadable_page_is_a_finding(self):
        (self.home / "projects/widgets.md").write_text("# widgets\n")
        self.assertEqual(
            self.check("projects/widgets.md"),
            ["finding: projects/widgets.md is unreadable: its first line is not ---"],
        )

    def test_a_tilde_path_names_the_checkout_under_home(self):
        user = self.checkout.parent
        self.env["HOME"] = str(user)
        self.track_files({"scripts/check.sh": "echo ok\n"})
        page = self.page().replace(str(self.checkout), "~/widgets")
        (self.home / "projects/widgets.md").write_text(page)
        self.assertEqual(
            self.check("projects/widgets.md")[-1], "draft: check: bash scripts/check.sh"
        )


    def test_a_check_line_outside_a_frontmatter_is_a_finding(self):
        (self.home / "projects/widgets.md").write_text("# widgets\ncheck: oops\n")
        self.assertEqual(
            self.check("projects/widgets.md"),
            ["finding: projects/widgets.md is unreadable: its first line is not ---"],
        )

    def test_a_missing_page_file_or_a_write_to_stdin_writes_nothing(self):
        missing = self.run_script("projects/nothing.md", "make test")
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(missing.stderr, "check-key.sh: no such page: projects/nothing.md\n")
        self.assertFalse((self.home / "projects/nothing.md").exists())
        stdin = self.run_script("-", "make test", stdin="---\n---\n")
        self.assertEqual(stdin.returncode, 2)


    def test_subfolder_defaults_release_files_and_placeholder_tests_are_left_out(self):
        web = (
            "name: Web\n"
            "defaults:\n"
            "  run:\n"
            "    working-directory: web\n"
            "jobs:\n"
            "  t:\n"
            "    steps:\n"
            "      - run: npm test\n"
        )
        release = "name: Ship it\njobs:\n  r:\n    steps:\n      - run: cargo test\n"
        self.track_files(
            {
                ".github/workflows/web.yml": web,
                ".github/workflows/release.yml": release,
                "package.json": '{"scripts": {"test": "echo \\"Error: no test specified\\" && exit 1", "lint": "eslint ."}}\n',
                "yarn.lock": "",
            }
        )
        self.page()
        self.assertEqual(
            self.check("projects/widgets.md"),
            ["missing", "candidate: yarn lint (package.json)", "draft: check: yarn lint"],
        )


if __name__ == "__main__":
    unittest.main()
