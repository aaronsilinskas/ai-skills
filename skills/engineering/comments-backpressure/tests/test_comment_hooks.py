from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "comment_hooks.py"

COMMENTED = {
    "a.py": "# {}\n",
    "a.sh": "# {}\n",
    "a.yaml": "# {}\n",
    "a.toml": "# {}\n",
    "a.c": "// {}\n",
    "a.ts": "// {}\n",
    "a.kt": "// {}\n",
    "a.rs": "// {}\n",
    "a.sql": "-- {}\n",
    "a.lua": "-- {}\n",
}
"""A one-line file per supported language, a comment holding the ``{}`` text."""


class HookTestCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def file(self, name: str, text: str, encoding: str = "utf-8") -> str:
        path = self.tmp / name
        path.write_text(text, encoding=encoding)
        return str(path)

    def commented(self, comment: str) -> list[str]:
        """One file per supported language, its second line a comment holding ``comment``."""
        folder = Path(tempfile.mkdtemp(dir=self.tmp)).relative_to(self.tmp)
        return [
            self.file(str(folder / name), "x = 1\n" + line.format(comment))
            for name, line in COMMENTED.items()
        ]

    def run_hook(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True
        )


class SectionBannersTest(HookTestCase):
    def test_a_banner_comment_is_refused_in_each_language(self) -> None:
        for banner in ["-" * 10, "=" * 24, "--- name ---", "=== Setup ==="]:
            with self.subTest(banner=banner):
                paths = self.commented(banner)

                result = self.run_hook("section-banners", *paths)

                self.assertEqual(result.returncode, 1)
                for path in paths:
                    self.assertIn(f"{path}:2: section banner", result.stderr)

    def test_a_comment_that_is_no_banner_passes(self) -> None:
        for comment in ["-" * 9, "a plain comment", "x --- y", "see --help"]:
            with self.subTest(comment=comment):
                result = self.run_hook("section-banners", *self.commented(comment))

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_sql_banner_written_with_the_prefix_as_its_rule_is_refused(self) -> None:
        for line in ["-" * 12, "--- name ---"]:
            with self.subTest(line=line):
                path = self.file("a.sql", f"select 1;\n{line}\n")

                result = self.run_hook("section-banners", path)

                self.assertEqual(result.returncode, 1)

    def test_banner_text_in_strings_and_code_passes(self) -> None:
        for name, text in [
            ("a.py", 'RULE = "# ' + "-" * 20 + '"\nTITLE = """\n# --- name ---\n"""\n'),
            ("a.py", "x = 1  - 2\n"),
            ("a.ts", 'const rule = "' + "=" * 20 + '";\n'),
        ]:
            with self.subTest(name=name, text=text):
                path = self.file(name, text)

                result = self.run_hook("section-banners", path)

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_python_the_tokenizer_cant_read_is_skipped(self) -> None:
        path = self.file("a.py", 'x = """never closed\n# ' + "-" * 20 + "\n")

        result = self.run_hook("section-banners", path)

        self.assertEqual(result.returncode, 0, result.stderr)


class WorkTrackingTest(HookTestCase):
    def test_a_work_tracking_reference_in_a_comment_is_refused_in_each_language(self) -> None:
        for comment, match in [
            ("done in a later ticket", "later ticket"),
            ("tracked as issue 42", "issue 42"),
            ("tracked as issue #42", "issue #42"),
            ("tracked as Issue 42", "Issue 42"),
            ("works around #42", "#42"),
        ]:
            with self.subTest(comment=comment):
                paths = self.commented(comment)

                result = self.run_hook("work-tracking", *paths)

                self.assertEqual(result.returncode, 1)
                for path in paths:
                    self.assertIn(f"{path}:2: work-tracking reference {match}", result.stderr)

    def test_full_references_urls_and_near_misses_pass(self) -> None:
        for comment in [
            "works around owner/repo#42",
            "see https://github.com/owner/repo/issues/42",
            "a ticket worktree, sliced 3 ways",
            "colour #ff0000",
            "apostrophe is &#39;",
            "take slice 0 of the buffer",
        ]:
            with self.subTest(comment=comment):
                result = self.run_hook("work-tracking", *self.commented(comment))

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_an_all_digit_colour_is_refused_like_the_issue_number_it_looks_like(self) -> None:
        path = self.file("a.ts", "// text colour #333\n")

        result = self.run_hook("work-tracking", path)

        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{path}:1: work-tracking reference #333", result.stderr)

    def test_a_line_with_several_references_counts_once_and_lists_each(self) -> None:
        path = self.file("a.py", "# see #42 and #43\n")

        result = self.run_hook("work-tracking", path)

        lines = result.stderr.splitlines()
        self.assertEqual(lines[0], "work-tracking: 1 line(s) break its rule:")
        self.assertEqual(
            lines[1:3],
            [f"  {path}:1: work-tracking reference #42", f"  {path}:1: work-tracking reference #43"],
        )

    def test_a_python_comment_that_starts_with_an_issue_number_is_refused(self) -> None:
        path = self.file("a.py", "x = 1  #42\n")

        result = self.run_hook("work-tracking", path)

        self.assertEqual(result.returncode, 1)

    def test_issue_text_in_strings_and_code_passes(self) -> None:
        for name, text in [
            ("a.py", 'assert out == "closed #42 in a later ticket"\n'),
            ("a.py", 'URL = "issue 42"  # the issue URL\n'),
            ("a.sh", 'echo "see issue 42"\n'),
            ("a.ts", 'const ref = "#42";\n'),
        ]:
            with self.subTest(name=name, text=text):
                path = self.file(name, text)

                result = self.run_hook("work-tracking", path)

                self.assertEqual(result.returncode, 0, result.stderr)


class AnyRuleTest(HookTestCase):
    RULES = ["section-banners", "work-tracking"]

    def test_a_refusal_lists_every_finding_then_the_fix(self) -> None:
        first = self.file("a.py", "# " + "-" * 20 + "\n")
        second = self.file("b.sh", "echo ok\n# === Setup ===\n")

        result = self.run_hook("section-banners", first, second)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stderr.splitlines(),
            [
                "section-banners: 2 line(s) break its rule:",
                f"  {first}:1: section banner # {'-' * 20}",
                f"  {second}:2: section banner # === Setup ===",
                "  fix: delete the banner; if the file needs sections, split it into modules or "
                "functions",
            ],
        )
        self.assertEqual(result.stdout, "")

    def test_clean_files_pass_silently(self) -> None:
        path = self.file("a.py", "x = 1  # a plain comment\n")
        for rule in self.RULES:
            with self.subTest(rule=rule):
                result = self.run_hook(rule, path)

                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_a_file_of_an_unknown_language_is_skipped(self) -> None:
        path = self.file("notes.txt", "# " + "-" * 20 + "\n# fixed in a later ticket\n")
        for rule in self.RULES:
            with self.subTest(rule=rule):
                result = self.run_hook(rule, path)

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_comment_after_code_is_read_only_in_python(self) -> None:
        for name, text, code in [
            ("a.ts", "const x = 1; // " + "-" * 20 + "\n", 0),
            ("a.sh", "x=1 # " + "-" * 20 + "\n", 0),
            ("a.py", "x = 1  # " + "-" * 20 + "\n", 1),
        ]:
            with self.subTest(name=name):
                path = self.file(name, text)

                result = self.run_hook("section-banners", path)

                self.assertEqual(result.returncode, code, result.stderr)

    def assert_first_line_banner_refused(self, paths: list[str]) -> None:
        result = self.run_hook("section-banners", *paths)

        self.assertEqual(result.returncode, 1)
        for path in paths:
            self.assertIn(f"{path}:1: section banner", result.stderr)

    def test_a_suffix_is_read_in_any_case(self) -> None:
        paths = [
            self.file(name.upper(), line.format("-" * 20)) for name, line in COMMENTED.items()
        ]

        self.assert_first_line_banner_refused(paths)

    def test_a_byte_order_mark_hides_no_first_line_comment(self) -> None:
        paths = [
            self.file(name, line.format("-" * 20), encoding="utf-8-sig")
            for name, line in COMMENTED.items()
        ]

        self.assert_first_line_banner_refused(paths)

    def test_a_file_that_is_not_utf8_text_is_skipped(self) -> None:
        path = self.tmp / "a.py"
        path.write_bytes(b"# \xff " + b"-" * 20 + b"\n# issue 42\n")
        for rule in self.RULES:
            with self.subTest(rule=rule):
                result = self.run_hook(rule, str(path))

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_path_that_cant_be_read_is_skipped(self) -> None:
        dangling = self.tmp / "dangling.py"
        dangling.symlink_to(self.tmp / "missing")
        folder = self.tmp / "folder.py"
        folder.mkdir()
        for rule in self.RULES:
            for path in [dangling, folder]:
                with self.subTest(rule=rule, path=path.name):
                    result = self.run_hook(rule, str(path))

                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_the_script_passes_its_own_rules(self) -> None:
        for rule in self.RULES:
            with self.subTest(rule=rule):
                result = self.run_hook(rule, str(SCRIPT))

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_an_unknown_rule_is_a_usage_error(self) -> None:
        result = self.run_hook("no-such-rule", self.file("a.py", "x = 1\n"))

        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
