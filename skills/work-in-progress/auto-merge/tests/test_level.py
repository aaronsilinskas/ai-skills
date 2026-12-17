import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "level.sh")


def page(code_paths=None):
    lines = ["---", "path: ~/<dir>/example", "github: example-owner/example", "public: true"]
    if code_paths is not None:
        lines.append(f"code_paths: {code_paths}")
    return "\n".join(lines + ["---", "# example", ""])


class LevelScript(unittest.TestCase):
    def run_level(self, page_text, paths):
        with tempfile.TemporaryDirectory() as tmp:
            page_file = os.path.join(tmp, "example.md")
            with open(page_file, "w") as f:
                f.write(page_text)
            return subprocess.run(
                ["sh", SCRIPT, page_file],
                input="".join(p + "\n" for p in paths),
                capture_output=True,
                text=True,
            )

    def test_a_path_under_code_paths_makes_everything_else_and_names_that_path(self):
        result = self.run_level(page("src/, pyproject.toml"), ["README.md", "src/app.py"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "level: everything else\nset by: src/app.py (under code_paths entry src/)\n",
        )

    def test_a_page_without_code_paths_gives_everything_else(self):
        result = self.run_level(page(), ["README.md"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout, "level: everything else\nset by: the page has no code_paths key\n"
        )

    def test_paths_all_outside_code_paths_give_docs_only(self):
        result = self.run_level(page("src/, pyproject.toml"), ["README.md", "docs/src/a.md"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout, "level: docs only\nset by: no changed path is under code_paths\n"
        )

    def test_an_empty_code_paths_list_makes_every_pr_docs_only(self):
        result = self.run_level(page(","), ["src/app.py"])

        self.assertEqual(result.stdout.splitlines()[0], "level: docs only")

    def test_a_plain_entry_names_one_file_and_a_slash_entry_a_folder(self):
        cases = [
            ("pyproject.toml", "everything else"),
            ("pyproject.toml.bak", "docs only"),
            ("src", "docs only"),
            ("src/deep/x.py", "everything else"),
        ]
        for path, level in cases:
            with self.subTest(path=path):
                result = self.run_level(page("src/, pyproject.toml"), [path])
                self.assertEqual(result.stdout.splitlines()[0], f"level: {level}")

    def test_glob_entries_match_within_a_segment_unless_doubled(self):
        cases = [
            ("*.py", "code.py", "everything else"),
            ("*.py", ".hidden.py", "everything else"),
            ("*.py", "lib/x.py", "docs only"),
            ("**/*.py", "a/b/x.py", "everything else"),
            ("docs/**", "docs/adr/0001.md", "everything else"),
            ("pkg*/", "pkg_extra/a/b.json", "everything else"),
            ("pkg*/", "pkg.toml", "docs only"),
            ("v?.txt", "v1.txt", "everything else"),
            ("v?.txt", "v10.txt", "docs only"),
            ("src/[id].astro", "src/[id].astro", "everything else"),
            ("src/[slug]/*.astro", "src/[slug]/x.astro", "everything else"),
            ("src/[slug]/*.astro", "src/s/x.astro", "docs only"),
        ]
        for entry, path, level in cases:
            with self.subTest(entry=entry, path=path):
                result = self.run_level(page(entry), [path])
                self.assertEqual(result.stdout.splitlines()[0], f"level: {level}")

    def test_a_quoted_code_paths_value_is_read_without_its_quotes(self):
        result = self.run_level(page('"src/"'), ["src/a.py"])

        self.assertEqual(result.stdout.splitlines()[0], "level: everything else")

    def test_no_changed_path_is_refused_with_nothing_on_stdout(self):
        result = self.run_level(page("src/"), [])

        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("no changed path", result.stderr)

    def test_a_page_with_no_frontmatter_is_refused(self):
        result = self.run_level("# example\n", ["README.md"])

        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("no frontmatter", result.stderr)

    def test_a_code_paths_with_no_list_or_an_absolute_entry_fails_closed(self):
        for value in ("", '""', "true", "/src/", "src/, ./lib/", "../x"):
            with self.subTest(value=value):
                result = self.run_level(page(value), ["README.md"])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines()[0], "level: everything else")


if __name__ == "__main__":
    unittest.main()
