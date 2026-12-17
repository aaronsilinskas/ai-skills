import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "allow.sh")
PREFIX = (
    '- **Auto-merge.** After opening a PR in a project named here, call the Skill tool with'
    ' "auto-merge" for its PR mode. Levels that may auto-merge: '
)
HOME_RULES = "# Agent notes\n\n- **Start here.** Sessions start in this home.\n"


class AllowScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def agents(self, text):
        with open(os.path.join(self.home, "AGENTS.md"), "w") as f:
            f.write(text)

    def read_agents(self):
        with open(os.path.join(self.home, "AGENTS.md")) as f:
            return f.read()

    def run_allow(self, *args):
        return subprocess.run(
            ["sh", SCRIPT, *args], cwd=self.home, capture_output=True, text=True
        )

    def test_write_adds_the_line_that_turns_the_skill_on_with_the_project_levels(self):
        self.agents(HOME_RULES)

        result = self.run_allow("write", "example", "docs only")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "written: AGENTS.md\n")
        self.assertEqual(self.read_agents(), HOME_RULES + PREFIX + "example: docs only.\n")

    def test_write_sets_one_project_in_place_and_keeps_the_others(self):
        self.agents(HOME_RULES + PREFIX + "alpha: none; example: docs only.\n\n## More\n")

        result = self.run_allow("write", "example", "everything else", "docs only")

        self.assertEqual(result.stdout, "written: AGENTS.md\n")
        self.assertEqual(
            self.read_agents(),
            HOME_RULES + PREFIX + "alpha: none; example: docs only, everything else.\n\n## More\n",
        )

    def test_write_adds_a_new_project_after_the_listed_ones(self):
        self.agents(PREFIX + "alpha: docs only.\n")

        self.run_allow("write", "example", "none")

        self.assertEqual(self.read_agents(), PREFIX + "alpha: docs only; example: none.\n")

    def test_a_line_added_after_a_paragraph_gets_a_blank_line_first(self):
        self.agents("# Agent notes\n\nSome text.\n")

        self.run_allow("write", "example", "docs only")

        self.assertEqual(
            self.read_agents(), "# Agent notes\n\nSome text.\n\n" + PREFIX + "example: docs only.\n"
        )

    def test_a_rerun_with_the_same_levels_is_in_step(self):
        self.agents(PREFIX + "example: docs only.\n")

        result = self.run_allow("write", "example", "docs only")

        self.assertEqual(result.stdout, "in step: AGENTS.md\n")

    def test_print_shows_the_draft_and_writes_nothing(self):
        self.agents(HOME_RULES)

        result = self.run_allow("print", "example", "docs only")

        self.assertEqual(result.stdout, HOME_RULES + PREFIX + "example: docs only.\n")
        self.assertEqual(self.read_agents(), HOME_RULES)

    def test_read_prints_the_levels_the_line_allows_the_project(self):
        self.agents(PREFIX + "alpha: none; example: docs only, everything else.\n")

        result = self.run_allow("read", "example")

        self.assertEqual(
            (result.returncode, result.stdout), (0, "allowed: docs only, everything else\n")
        )

    def test_read_allows_nothing_without_a_listed_level(self):
        cases = [
            (HOME_RULES, "allowed: none (no auto-merge line)\n"),
            (PREFIX + "alpha: docs only.\n", "allowed: none (not listed)\n"),
            (PREFIX + "example: none.\n", "allowed: none (listed as none)\n"),
        ]
        for text, expected in cases:
            with self.subTest(expected=expected):
                self.agents(text)
                result = self.run_allow("read", "example")
                self.assertEqual((result.returncode, result.stdout), (1, expected))

    def test_a_line_it_cannot_read_is_a_finding_and_nothing_is_written(self):
        cases = [
            PREFIX + "example: all.\n",
            PREFIX + "example: docs only\n",
            PREFIX + "example: .\n",
            "- **Auto-merge.** Merge docs PRs.\n",
            PREFIX + "example: docs only.\n" + PREFIX + "alpha: none.\n",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.agents(text)
                result = self.run_allow("write", "example", "docs only")
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stdout.startswith("finding: "), result.stdout)
                self.assertEqual(self.read_agents(), text)

    def test_an_unknown_level_is_refused(self):
        self.agents(HOME_RULES)

        result = self.run_allow("write", "example", "docs")

        self.assertEqual(result.returncode, 2)
        self.assertIn("not a level: docs", result.stderr)
        self.assertEqual(self.read_agents(), HOME_RULES)

    def test_a_new_line_goes_before_the_home_section(self):
        self.agents("# Agent notes\n\nSome text.\n\n## Home\n\n- **Start here.** Rule.\n")

        self.run_allow("write", "example", "docs only")

        self.assertEqual(
            self.read_agents(),
            "# Agent notes\n\nSome text.\n\n" + PREFIX + "example: docs only.\n\n"
            "## Home\n\n- **Start here.** Rule.\n",
        )


if __name__ == "__main__":
    unittest.main()
