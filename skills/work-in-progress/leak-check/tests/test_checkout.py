"""The ``checkout`` script: the leak check on a checkout's tracked files, before a push."""

import unittest

from leak_home import TILDE, LeakHomeTest


class CheckoutTest(LeakHomeTest):
    def test_it_searches_the_tracked_files_of_a_linked_worktree_it_runs_in(self):
        worktree = self.linked_worktree(self.proto, self.proto / ".claude" / "worktrees" / "fix-7")
        (worktree / "notes.md").write_text("docs owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=worktree))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_pointed_at_a_linked_worktree_it_searches_that_worktree_wherever_it_runs(self):
        worktree = self.linked_worktree(self.proto, self.proto / ".claude" / "worktrees" / "fix-7")
        (self.proto / "notes.md").write_text("see owner/secret\n")

        result = self.run_script("checkout", str(worktree), cwd=self.proto)

        self.assert_passes(result)
        self.assertEqual(result.stdout, f"leak check found nothing in proto at {worktree}\n")

    def test_a_linked_worktree_outside_the_project_is_matched_to_its_main_checkout(self):
        worktree = self.linked_worktree(self.proto, self.user / "elsewhere" / "fix-7")
        (worktree / "notes.md").write_text("docs owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=worktree))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_a_linked_worktree_outside_the_project_may_name_its_path_once_the_home_allows_it(self):
        self.write_home_file(f'[leak]\nown = ["owner/home"]\nallow = ["{TILDE}/elsewhere"]\n')
        text = f"see {TILDE}/elsewhere/fix-7/notes.md\n"

        worktree = self.linked_worktree(self.proto, self.user / "elsewhere" / "fix-7", text)

        self.assert_passes(self.run_script("checkout", cwd=worktree))

    def assert_worktree_may_not_name_its_own_path(self, folder: str) -> None:
        path = f"{TILDE}/{folder}/notes.md"
        worktree = self.linked_worktree(self.proto, self.user / folder, f"see {path}\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=worktree))

        self.assertIn(f"notes.md:1: outside path {path}", refusal)

    def test_a_linked_worktree_outside_the_project_may_not_name_its_own_path(self):
        self.assert_worktree_may_not_name_its_own_path("elsewhere/fix-7")

    def test_a_linked_worktree_inside_the_home_may_not_name_its_own_path(self):
        self.assert_worktree_may_not_name_its_own_path("dev/home/.claude/worktrees/fix-7")

    def test_a_linked_worktree_inside_another_project_may_not_name_its_own_path(self):
        self.assert_worktree_may_not_name_its_own_path("work/site/trees/fix-7")

    def test_a_linked_worktree_of_a_private_project_is_skipped(self):
        worktree = self.linked_worktree(self.site, self.user / "trees" / "site" / "fix-7")
        (worktree / "notes.md").write_text("see owner/secret\n")

        result = self.run_script("checkout", str(worktree), cwd=self.tmp)

        self.assert_passes(result)
        self.assertEqual(
            result.stdout,
            f"leak check skipped in site at {worktree}: the project is private, so it has"
            " nothing to check\n",
        )

    def test_a_standalone_repo_under_a_projects_folder_is_not_a_worktree_of_it(self):
        standalone = self.repo(self.proto / ".claude" / "worktrees" / "fix-7", "clean\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=standalone))

        self.assertIn(f"refused: {standalone} is not the main checkout", refusal)

    def test_a_checkout_the_home_does_not_register_is_refused_with_how_to_run_it_from_its_home(
        self,
    ):
        elsewhere = self.repo(self.tmp / "elsewhere", "see owner/home\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=elsewhere))

        self.assertIn(f"refused: {elsewhere} is not the main checkout", refusal)
        self.assertIn("of one of this home's projects", refusal)
        self.assertIn(
            "if it belongs to another home, run the leak check there, with LEAK_CHECK_HOME set to",
            refusal,
        )
        self.assertIn("otherwise run from the root of one of", refusal)
        self.assertNotIn("own reference", refusal)

    def test_a_passed_path_outside_any_project_is_refused_with_a_fix_offering_to_pass_one(self):
        elsewhere = self.repo(self.tmp / "elsewhere", "clean\n")
        self.repo(self.proto)

        refusal = self.assert_refused(self.run_script("checkout", str(elsewhere)))

        self.assertIn("otherwise run from, or pass, the root of one of", refusal)

    def test_pointed_at_a_path_outside_any_git_checkout_is_refused_naming_that_path(self):
        self.repo(self.proto)
        nowhere = self.tmp / "no" / "such" / "dir"

        refusal = self.assert_refused(self.run_script("checkout", str(nowhere)))

        self.assertIn(f"could not find a git checkout at {nowhere}", refusal)

    def test_more_than_one_checkout_is_a_usage_error(self):
        self.repo(self.proto)

        result = self.run_script("checkout", str(self.proto), str(self.proto))

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("usage:", result.stderr)

    def test_a_tracked_file_that_is_not_utf8_is_still_searched(self):
        self.repo(self.proto)
        (self.proto / "latin1.md").write_bytes(f"caf\xe9 see {TILDE}/dev/secret/x\n".encode("latin-1"))
        self.git(self.proto, "add", "latin1.md")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"latin1.md:1: outside path {TILDE}/dev/secret/x", refusal)

    def test_a_tracked_file_git_calls_binary_for_a_nul_byte_is_still_searched(self):
        self.repo(self.proto)
        (self.proto / "data.bin").write_bytes(f"a\0b\nsee {TILDE}/dev/secret/x\n".encode())
        self.git(self.proto, "add", "data.bin")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"data.bin:2: outside path {TILDE}/dev/secret/x", refusal)

    def test_a_path_in_a_binary_file_ends_at_a_nul_byte(self):
        self.repo(self.proto)
        (self.proto / "data.bin").write_bytes(f"see {TILDE}/dev/secret/x\0y\n".encode())
        self.git(self.proto, "add", "data.bin")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"data.bin:1: outside path {TILDE}/dev/secret/x (fix:", refusal)

    def test_a_short_tilde_path_in_a_binary_file_is_noise_and_passes(self):
        self.repo(self.proto)
        noise = ["/\xff\xfe", "uL/\xc3\x28", "/.V", "N7/A", "/4n$", "/ab/c"]
        text = b"\0" + b" ".join(TILDE.encode() + n.encode("latin-1") for n in noise) + b"\n"
        (self.proto / "image.png").write_bytes(text)
        self.git(self.proto, "add", "image.png")

        self.assert_passes(self.run_script("checkout"))

    def test_a_byte_that_is_not_text_inside_a_path_in_a_text_file_keeps_the_path_whole(self):
        dollar, slash_home, bad = "$", "/" + "home", "\ufffd"
        cases = {
            "a Latin-1 folder under ~": (f"{TILDE}/caf\xe9/priv/x", f"{TILDE}/caf{bad}/priv/x"),
            "a Latin-1 user under /home": (
                f"{slash_home}/j\xf6rg/dev/priv",
                f"{slash_home}/j{bad}rg/dev/priv",
            ),
            "a Latin-1 folder under the home variable": (
                f"{dollar}HOME/r\xe9sum.../priv",
                f"{dollar}HOME/r{bad}sum.../priv",
            ),
        }
        for case, (text, path) in cases.items():
            with self.subTest(case):
                self.repo(self.proto)
                (self.proto / "notes.md").write_bytes(f"see {text}\n".encode("latin-1"))
                self.git(self.proto, "add", "notes.md")

                refusal = self.assert_refused(self.run_script("checkout"))

                self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_control_byte_inside_a_path_in_a_text_file_keeps_the_path_whole(self):
        path = f"{TILDE}/de\x01v/priv"

        refusal = self.assert_refused(self.check(f"see {path}\n"))

        self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_tracked_file_gitattributes_marks_binary_is_still_searched(self):
        self.repo(self.proto, f"see {TILDE}/dev/secret/x\n")
        (self.proto / ".gitattributes").write_text("notes.md -diff\n")
        self.git(self.proto, "add", ".gitattributes")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"notes.md:1: outside path {TILDE}/dev/secret/x", refusal)

    def test_a_tracked_line_holding_a_form_feed_is_searched(self):
        self.repo(self.proto, f"a\fb see {TILDE}/dev/secret/x\n")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"notes.md:1: outside path {TILDE}/dev/secret/x", refusal)

    def test_a_tracked_line_holding_a_carriage_return_is_searched(self):
        self.repo(self.proto, f"a\rb see {TILDE}/dev/secret/x\n")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"notes.md:1: outside path {TILDE}/dev/secret/x", refusal)

    def test_a_tracked_file_whose_name_holds_a_colon_is_searched(self):
        self.repo(self.proto, f"see {TILDE}/dev/secret/x\n", name="a:b.md")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn(f"a:b.md:1: outside path {TILDE}/dev/secret/x", refusal)

    def test_it_searches_the_working_trees_tracked_files_not_untracked_ones(self):
        self.repo(self.proto, "clean\n")
        (self.proto / "untracked.md").write_text(f"see {TILDE}/outside/x\n")
        (self.proto / "notes.md").write_text("see owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)
        self.assertNotIn("untracked.md", refusal)


if __name__ == "__main__":
    unittest.main()
