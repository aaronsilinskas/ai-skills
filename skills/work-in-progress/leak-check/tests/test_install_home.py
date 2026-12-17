"""The install step in a home: the leak-check home file and env variable, beside kaizen's."""

import json
import unittest

from leak_home import TILDE, LeakHomeTest

HOME_PATH = f"{TILDE}/dev/home"
"""The fixture home's path as the home writes it, put in place of ``HOME_PATH`` below."""

KAIZEN_FILE = """\
# kaizen's home marker.

[leak]
# The home's own repo and path.
own = ["owner/home", "HOME_PATH"]
allow = []

[other]
key = "kept"
"""

LEAK_TABLE = """\
[leak]
# The home's own repo and path.
own = ["owner/home", "HOME_PATH"]
allow = []
"""

SETTINGS = """\
{
  "permissions": {"deny": ["Bash(git stash*)"]},
  "env": {
    "KAIZEN_HOME": "HOME_PATH",
    "OTHER": "1"
  }
}
"""

SETTINGS_WRITTEN = """\
{
  "permissions": {"deny": ["Bash(git stash*)"]},
  "env": {
    "KAIZEN_HOME": "HOME_PATH",
    "LEAK_CHECK_HOME": "HOME_PATH",
    "OTHER": "1"
  }
}
"""


class InstallHomeTest(LeakHomeTest):
    def setUp(self) -> None:
        super().setUp()
        (self.home / "leak-check.toml").unlink()
        self.write_home_file(KAIZEN_FILE.replace("HOME_PATH", HOME_PATH), name="kaizen.toml")
        self.settings = self.home / ".claude" / "settings.json"
        self.settings.parent.mkdir()
        self.settings.write_text(SETTINGS.replace("HOME_PATH", HOME_PATH))
        self.repo(self.home, "home\n")

    def install(self, mode: str):
        return self.run_script("install", "home", mode, cwd=self.home, env=self.env(LEAK_CHECK_HOME=""))

    def test_check_reports_the_missing_home_file_and_variable(self):
        check = self.install("check")

        self.assertEqual(
            (check.returncode, check.stdout),
            (1, "missing: leak-check.toml\nmissing: env.LEAK_CHECK_HOME in .claude/settings.json\n"),
            check.stderr,
        )

    def test_write_copies_the_leak_table_and_adds_the_variable_beside_kaizens(self):
        kaizen = (self.home / "kaizen.toml").read_text()

        written = self.install("write")

        self.assertEqual(written.stdout, "written: leak-check.toml\nwritten: .claude/settings.json\n")
        self.assertEqual(
            (self.home / "leak-check.toml").read_text(), LEAK_TABLE.replace("HOME_PATH", HOME_PATH)
        )
        self.assertEqual(self.settings.read_text(), SETTINGS_WRITTEN.replace("HOME_PATH", HOME_PATH))
        self.assertEqual((self.home / "kaizen.toml").read_text(), kaizen)

    def test_a_linked_worktree_of_the_home_writes_the_main_checkouts_path(self):
        self.git(self.home, "commit", "-q", "-m", "home")
        tree = self.user / "dev" / "home-tree"
        self.git(self.home, "worktree", "add", "-q", str(tree))

        self.run_script("install", "home", "write", cwd=tree, env=self.env(LEAK_CHECK_HOME=""))

        settings = json.loads((tree / ".claude" / "settings.json").read_text())
        self.assertEqual(settings["env"]["LEAK_CHECK_HOME"], HOME_PATH)

    def test_line_endings_are_kept(self):
        self.settings.write_bytes(SETTINGS.replace("HOME_PATH", HOME_PATH).replace("\n", "\r\n").encode())

        self.install("write")

        self.assertEqual(
            self.settings.read_bytes(),
            SETTINGS_WRITTEN.replace("HOME_PATH", HOME_PATH).replace("\n", "\r\n").encode(),
        )

    def test_the_leak_check_finds_the_home_through_the_written_variable(self):
        self.install("write")
        home = json.loads(self.settings.read_text())["env"]["LEAK_CHECK_HOME"]

        self.repo(self.proto, "clean\n")
        result = self.run_script("checkout", env=self.env(LEAK_CHECK_HOME=home))

        self.assert_passes(result)

    def test_check_and_diff_write_nothing_and_diff_shows_every_change(self):
        self.install("check")
        diff = self.install("diff")

        self.assertIn("+++ leak-check.toml (proposed)\n", diff.stdout)
        self.assertIn(f'+    "LEAK_CHECK_HOME": "{HOME_PATH}",\n', diff.stdout)

        self.assertFalse((self.home / "leak-check.toml").exists())
        self.assertEqual(self.settings.read_text(), SETTINGS.replace("HOME_PATH", HOME_PATH))

    def test_a_rerun_reports_in_step(self):
        self.install("write")

        check = self.install("check")
        written = self.install("write")

        self.assertEqual((check.returncode, check.stdout), (0, "in step\n"), check.stderr)
        self.assertEqual(written.stdout, "in step\n")

    def test_differing_leak_tables_are_reported_and_neither_file_is_written(self):
        self.install("write")
        kaizen = self.home / "kaizen.toml"
        kaizen.write_text(kaizen.read_text().replace("allow = []", 'allow = ["owner/old"]'))
        before = ((self.home / "leak-check.toml").read_text(), kaizen.read_text())

        check = self.install("check")
        written = self.install("write")

        self.assertEqual(check.returncode, 1)
        self.assertIn(
            "finding: the [leak] tables of leak-check.toml and kaizen.toml differ (leak.allow)",
            check.stdout,
        )
        self.assertEqual(written.returncode, 1)
        self.assertNotIn("written:", written.stdout)
        self.assertEqual(((self.home / "leak-check.toml").read_text(), kaizen.read_text()), before)

    def test_a_home_with_no_settings_file_gets_one(self):
        self.settings.unlink()

        self.install("write")

        self.assertEqual(
            json.loads(self.settings.read_text()), {"env": {"LEAK_CHECK_HOME": HOME_PATH}}
        )

    def test_a_settings_file_with_no_env_gets_one_last(self):
        self.settings.write_text('{\n  "permissions": {}\n}\n')

        self.install("write")

        self.assertEqual(
            self.settings.read_text(),
            '{\n  "permissions": {},\n  "env": {\n    "LEAK_CHECK_HOME": "' + HOME_PATH + '"\n  }\n}\n',
        )

    def test_a_variable_naming_another_root_is_masked_wherever_the_diff_shows_it(self):
        settings = SETTINGS_WRITTEN.replace("HOME_PATH", f"{TILDE}/dev/\u00e9lsewhere")
        self.settings.write_text(settings)

        check = self.install("check")
        diff = self.install("diff")

        self.assertIn(
            "differs: env.LEAK_CHECK_HOME in .claude/settings.json does not name this home\n",
            check.stdout,
        )
        self.assertNotIn("lsewhere", diff.stdout)
        self.assertIn('-    "LEAK_CHECK_HOME": "<another root>",\n', diff.stdout)
        self.assertIn('     "KAIZEN_HOME": "<another root>",\n', diff.stdout)

    def test_a_home_with_neither_file_is_a_finding(self):
        (self.home / "kaizen.toml").unlink()

        check = self.install("check")

        self.assertEqual(check.returncode, 1)
        self.assertIn("finding: no leak-check.toml and no kaizen.toml", check.stdout)


if __name__ == "__main__":
    unittest.main()
