"""The install step in a repo: the copied scripts and the hook entry that runs them."""

import subprocess
import unittest

from leak_home import HOME_FILE, SCRIPTS, TILDE, LeakHomeTest

COPIES = ("leak_check.py", "staged.sh", "checkout.sh", "text.sh")

NEW_CONFIG = """\
repos:
  - repo: local
    hooks:
      - id: leak-check
        name: leak check
        entry: sh .leak-check/staged.sh
        language: system
        pass_filenames: false
"""

KAIZEN_CONFIG = """\
# A comment the install keeps.
exclude: ^vendor/
repos:
    - repo: local
      hooks:
          - id: kaizen-leak-check
            name: kaizen leak check
            entry: kaizen hook leak-check
            language: system
            pass_filenames: false

          - id: kaizen-prose-marks
            name: kaizen prose marks
            entry: kaizen hook prose-marks
            language: system
"""

KAIZEN_CONFIG_REPLACED = """\
# A comment the install keeps.
exclude: ^vendor/
repos:
    - repo: local
      hooks:
          - id: leak-check
            name: leak check
            entry: sh .leak-check/staged.sh
            language: system
            pass_filenames: false

          - id: kaizen-prose-marks
            name: kaizen prose marks
            entry: kaizen hook prose-marks
            language: system
"""

OTHER_CONFIG = """\
repos:
  - repo: https://example.com/hooks
    rev: v1
    hooks:
      - id: trailing-whitespace
# A trailing comment.
"""

OTHER_CONFIG_APPENDED = """\
repos:
  - repo: https://example.com/hooks
    rev: v1
    hooks:
      - id: trailing-whitespace
  - repo: local
    hooks:
      - id: leak-check
        name: leak check
        entry: sh .leak-check/staged.sh
        language: system
        pass_filenames: false
# A trailing comment.
"""


class InstallRepoTest(LeakHomeTest):
    def setUp(self) -> None:
        super().setUp()
        self.repo(self.proto, "clean\n")
        self.config = self.proto / ".pre-commit-config.yaml"

    def install(self, mode: str):
        return self.run_script("install", "repo", mode)

    def run_hook(self) -> subprocess.CompletedProcess[str]:
        """The installed hook entry's command, run from ``proto``'s root as pre-commit runs it."""
        return subprocess.run(
            ["sh", ".leak-check/staged.sh"],
            cwd=self.proto,
            capture_output=True,
            text=True,
            env=self.env(),
        )

    def files(self) -> dict[str, str]:
        """Every file in ``proto``'s checkout outside ``.git``, by its relative path."""
        return {
            str(p.relative_to(self.proto)): p.read_text()
            for p in sorted(self.proto.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(self.proto).parts
        }

    def assert_copies_equal_the_skills(self) -> None:
        for name in COPIES:
            self.assertEqual(
                (self.proto / ".leak-check" / name).read_bytes(), (SCRIPTS / name).read_bytes(), name
            )

    def test_a_repo_with_no_config_gets_the_copies_and_a_new_config(self):
        check = self.install("check")

        self.assertEqual(check.returncode, 1, check.stderr)
        self.assertEqual(
            check.stdout,
            "".join(f"missing: .leak-check/{name}\n" for name in COPIES)
            + "missing: .pre-commit-config.yaml\n",
        )

        written = self.install("write")

        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertEqual(
            written.stdout,
            "".join(f"written: .leak-check/{name}\n" for name in COPIES)
            + "written: .pre-commit-config.yaml\n",
        )
        self.assert_copies_equal_the_skills()
        self.assertEqual(self.config.read_text(), NEW_CONFIG)

    def test_check_and_diff_write_nothing(self):
        before = self.files()

        self.install("check")
        diff = self.install("diff")

        self.assertEqual(diff.returncode, 0, diff.stderr)
        self.assertEqual(self.files(), before)
        for name in COPIES:
            self.assertIn(f"new file .leak-check/{name}: a copy of the skill's {name}", diff.stdout)
        self.assertIn("+++ .pre-commit-config.yaml (proposed)\n", diff.stdout)
        self.assertIn("+        entry: sh .leak-check/staged.sh\n", diff.stdout)

    def test_kaizens_leak_check_entry_is_replaced_and_every_other_byte_kept(self):
        self.config.write_text(KAIZEN_CONFIG)

        check = self.install("check")
        self.assertIn(
            "replace: kaizen's leak-check hook entry in .pre-commit-config.yaml\n", check.stdout
        )
        self.install("write")

        self.assertEqual(self.config.read_text(), KAIZEN_CONFIG_REPLACED)

    def test_kaizens_entry_is_replaced_whatever_the_space_after_its_dash(self):
        self.config.write_text(KAIZEN_CONFIG.replace("- id: kaizen-leak", "-   id: kaizen-leak").replace(
            "            name: kaizen leak check\n            entry: kaizen hook leak-check\n"
            "            language: system\n            pass_filenames: false\n",
            "              name: kaizen leak check\n              entry: kaizen hook leak-check\n"
            "              language: system\n              pass_filenames: false\n",
        ))

        self.install("write")

        self.assertIn(
            "          -   id: leak-check\n              name: leak check\n"
            "              entry: sh .leak-check/staged.sh\n",
            self.config.read_text(),
        )

    def test_line_endings_are_kept(self):
        self.config.write_bytes(KAIZEN_CONFIG.replace("\n", "\r\n").encode())

        self.install("write")

        self.assertEqual(self.config.read_bytes(), KAIZEN_CONFIG_REPLACED.replace("\n", "\r\n").encode())

    def test_a_config_without_the_entry_gets_a_new_local_repo_item(self):
        self.config.write_text(OTHER_CONFIG)

        self.install("write")

        self.assertEqual(self.config.read_text(), OTHER_CONFIG_APPENDED)

    def test_a_rerun_reports_in_step_and_writes_nothing(self):
        self.install("write")
        before = self.files()

        check = self.install("check")
        written = self.install("write")
        diff = self.install("diff")

        self.assertEqual((check.returncode, check.stdout), (0, "in step\n"), check.stderr)
        self.assertEqual((written.returncode, written.stdout), (0, "in step\n"), written.stderr)
        self.assertEqual(diff.stdout, "")
        self.assertEqual(self.files(), before)

    def test_a_drifted_copy_is_reported_shown_and_updated(self):
        self.install("write")
        drifted = self.proto / ".leak-check" / "staged.sh"
        drifted.write_text(drifted.read_text() + "echo edited\n")

        check = self.install("check")
        diff = self.install("diff")
        written = self.install("write")

        self.assertEqual((check.returncode, check.stdout), (1, "differs: .leak-check/staged.sh\n"))
        self.assertIn("-echo edited\n", diff.stdout)
        self.assertEqual(written.stdout, "written: .leak-check/staged.sh\n")
        self.assert_copies_equal_the_skills()

    def test_the_copies_and_the_entry_name_no_home_and_the_copied_hook_runs(self):
        # The fixture's owner is the word "owner", which the scripts' own examples use too.
        self.write_home_file(HOME_FILE + 'allow = ["owner/repo", "owner/example"]\n')
        self.install("write")
        self.git(self.proto, "add", ".")

        for text in self.files().values():
            self.assertNotIn(str(self.home), text)
            self.assertNotIn(f"{TILDE}/dev/home", text)
            self.assertNotIn("owner/home", text)
        self.assert_passes(self.run_hook())

        (self.proto / "notes.md").write_text(f"see {TILDE}/outside/x\n")
        self.git(self.proto, "add", "notes.md")
        self.assert_refused(self.run_hook())


if __name__ == "__main__":
    unittest.main()
