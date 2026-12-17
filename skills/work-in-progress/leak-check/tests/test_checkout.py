"""The ``checkout`` script: the leak check on a checkout's tracked files, before a push."""

import unittest

from leak_home import TILDE, LeakHomeTest


class CheckoutTest(LeakHomeTest):
    def test_it_searches_the_tracked_files_of_a_ticket_worktree_it_runs_in(self):
        worktree = self.repo(self.user / "trees" / "proto" / "fix-7-thing", "docs owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=worktree))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_pointed_at_a_ticket_worktree_it_searches_that_worktree_wherever_it_runs(self):
        worktree = self.repo(self.user / "trees" / "proto" / "fix-7-thing", "clean\n")
        self.repo(self.proto, "see owner/secret\n")

        result = self.run_script("checkout", str(worktree), cwd=self.proto)

        self.assert_passes(result)
        self.assertEqual(result.stdout, f"leak check found nothing in proto at {worktree}\n")

    def test_a_linked_worktree_outside_the_worktree_root_is_matched_to_its_main_checkout(self):
        self.repo(self.proto, "clean\n")
        self.git(self.proto, "commit", "-q", "-m", "init")
        worktree = self.user / "elsewhere" / "fix-7-thing"
        self.git(self.proto, "worktree", "add", "-q", str(worktree))
        (worktree / "notes.md").write_text("docs owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=worktree))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_a_linked_worktree_outside_the_worktree_root_may_name_its_own_path(self):
        self.repo(self.proto, "clean\n")
        self.git(self.proto, "commit", "-q", "-m", "init")
        worktree = self.user / "elsewhere" / "fix-7-thing"
        self.git(self.proto, "worktree", "add", "-q", str(worktree))
        (worktree / "notes.md").write_text(f"see {TILDE}/elsewhere/fix-7-thing/notes.md\n")

        self.assert_passes(self.run_script("checkout", cwd=worktree))

    def test_a_worktree_under_a_private_projects_worktree_root_is_skipped(self):
        worktree = self.repo(self.user / "trees" / "site" / "fix-7-thing", "see owner/secret\n")

        result = self.run_script("checkout", str(worktree), cwd=self.tmp)

        self.assert_passes(result)
        self.assertIn("leak check skipped in site at", result.stdout)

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

    def test_it_searches_the_working_trees_tracked_files_not_untracked_ones(self):
        self.repo(self.proto, "clean\n")
        (self.proto / "untracked.md").write_text(f"see {TILDE}/outside/x\n")
        (self.proto / "notes.md").write_text("see owner/secret\n")

        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)
        self.assertNotIn("untracked.md", refusal)


if __name__ == "__main__":
    unittest.main()
