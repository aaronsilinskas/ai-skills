"""Tests for the prose-marks commit hook, run as a whole on files in a temporary folder."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prose_marks.py"

EM_DASH = "\u2014"
EN_DASH = "\u2013"
CURLY_QUOTES = "\u2018\u2019\u201c\u201d"


class ProseMarksTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def file(self, name: str, text: str) -> str:
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_hook(self, *paths: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *paths],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=self.tmp,
        )

    def test_an_em_dash_in_markdown_is_refused_naming_file_line_and_mark(self) -> None:
        path = self.file("a.md", f"fine\nnot {EM_DASH} fine\n")

        result = self.run_hook(path)

        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{path}:2: prose mark em dash (U+2014)", result.stderr)
        self.assertNotIn(f"{path}:1", result.stderr)

    def test_each_curly_quote_in_markdown_is_refused(self) -> None:
        for mark in CURLY_QUOTES:
            with self.subTest(mark=f"U+{ord(mark):04X}"):
                path = self.file("a.md", f"a {mark}quote\n")

                result = self.run_hook(path)

                self.assertEqual(result.returncode, 1)
                self.assertIn(f"{path}:1: prose mark", result.stderr)

    def test_a_refusal_counts_each_offending_line_once(self) -> None:
        path = self.file("a.md", f"{EM_DASH} \u201cboth\u201d\n{EM_DASH}\nfine\n")

        first = self.run_hook(path).stderr.splitlines()[0]

        self.assertEqual(first, "prose-marks: 2 line(s) break its rule:")

    def test_a_refusal_ends_with_the_fix(self) -> None:
        path = self.file("a.md", f"{EM_DASH}\n")

        last = self.run_hook(path).stderr.splitlines()[-1]

        self.assertTrue(last.startswith("  fix: replace each mark with a plain one"))

    def test_every_offending_file_is_listed_in_one_refusal(self) -> None:
        first = self.file("a.md", f"{EM_DASH}\n")
        second = self.file("b.md", f"ok\n{EM_DASH}\n")

        result = self.run_hook(first, second)

        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{first}:1:", result.stderr)
        self.assertIn(f"{second}:2:", result.stderr)

    def test_a_markdown_extension_counts_whatever_its_case(self) -> None:
        path = self.file("a.MARKDOWN", f"{EM_DASH}\n")

        self.assertEqual(self.run_hook(path).returncode, 1)

    def test_en_dashes_and_plain_marks_pass_silently(self) -> None:
        path = self.file("a.md", f"pages 1{EN_DASH}5, \"plain\" and 'plain' - fine\n")

        result = self.run_hook(path)

        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_a_file_that_is_not_markdown_is_skipped(self) -> None:
        path = self.file("a.py", f'TEXT = "{EM_DASH}"\n')

        self.assertEqual(self.run_hook(path).returncode, 0)

    def test_a_path_that_cant_be_read_is_skipped(self) -> None:
        dangling = self.tmp / "dangling.md"
        dangling.symlink_to(self.tmp / "missing")
        folder = self.tmp / "folder.md"
        folder.mkdir()
        for path in (dangling, folder):
            with self.subTest(path=path.name):
                result = self.run_hook(str(path))

                self.assertEqual((result.returncode, result.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
