"""The ``text`` script: the leak check on issue, PR or comment text bound for GitHub."""

import unittest

from leak_home import TILDE, LeakHomeTest


class TextTest(LeakHomeTest):
    def setUp(self) -> None:
        super().setUp()
        self.repo(self.proto)

    def test_text_pointing_outside_the_project_is_refused_naming_the_file_line_rule_and_fix(self):
        title = self.tmp / "title.txt"
        title.write_text("Fix it\n")
        body = self.tmp / "body.md"
        body.write_text(f"Why.\nsee {TILDE}/dev/elsewhere and owner/site\n")

        refusal = self.assert_refused(self.run_script("text", str(title), str(body)))

        self.assertIn("leak check: text for GitHub points outside this project", refusal)
        self.assertIn(
            f"{body} line 2: outside path {TILDE}/dev/elsewhere (fix: remove it, write it as",
            refusal,
        )
        self.assertIn(f"{body} line 2: private repo owner/site (fix: remove it, or add it to", refusal)
        self.assertIn("fix: fix each line as it says, then rerun", refusal)
        self.assertNotIn("register", refusal)
        self.assertNotIn(str(title), refusal)

    def test_text_holding_a_nul_byte_inside_a_path_is_refused_not_a_traceback(self):
        path = f"{TILDE}/de\0v/priv"
        self.repo(self.proto)

        refusal = self.assert_refused(self.run_script("text", stdin=f"see {path}\n"))

        self.assertIn(f"stdin line 1: outside path {path} (fix:", refusal)

    def test_text_on_stdin_is_checked_with_no_file_or_a_dash(self):
        for args in ([], ["-"]):
            with self.subTest(args=args):
                result = self.run_script("text", *args, stdin="ok\npart of owner/home\n")

                self.assertIn("stdin line 2: own reference owner/home", self.assert_refused(result))

    def test_a_private_project_passes_text_every_rule_refuses_and_says_it_checked_nothing(self):
        self.repo(self.site)
        text = f"part of owner/home, see {TILDE}/dev/elsewhere and owner/secret\n"

        result = self.run_script("text", cwd=self.site, stdin=text)

        self.assert_passes(result)
        self.assertEqual(
            result.stdout,
            "leak check skipped in the text for site: the project is private, so it has nothing"
            " to check\n",
        )

    def test_text_naming_only_the_project_public_repos_placeholders_and_third_parties_passes(self):
        text = f"{TILDE}/dev/proto/src, {TILDE}/<dir>/<name>, owner/proto#4 and astral-sh/uv\n"

        result = self.run_script("text", stdin=text)

        self.assert_passes(result)
        self.assertEqual(result.stdout, "leak check found nothing in the text for proto\n")

    def test_from_a_linked_worktree_it_checks_for_the_worktrees_project(self):
        worktree = self.linked_worktree(self.site, self.user / "elsewhere" / "fix-7")

        result = self.run_script("text", cwd=worktree, stdin="see owner/secret\n")

        self.assert_passes(result)
        self.assertEqual(
            result.stdout,
            "leak check skipped in the text for site: the project is private, so it has nothing"
            " to check\n",
        )

    def test_an_unreadable_file_is_refused_naming_it(self):
        missing = self.tmp / "missing.md"

        refusal = self.assert_refused(self.run_script("text", str(missing)))

        self.assertIn(f"could not read {missing}", refusal)


if __name__ == "__main__":
    unittest.main()
