"""The ``staged`` script: the leak check on the index, the mode the home's hook runs before a commit."""

import unittest

from leak_home import TILDE, LeakHomeTest


class StagedTest(LeakHomeTest):
    def staged_and_working_tree(self, staged: str, working: str) -> None:
        """``proto``'s checkout, its ``notes.md`` holding *staged* in the index and *working* on
        disk."""
        self.repo(self.proto, staged)
        (self.proto / "notes.md").write_text(working)

    def test_it_searches_the_index_not_the_working_tree(self):
        self.staged_and_working_tree(f"see {TILDE}/outside/x\n", "clean now\n")

        refusal = self.assert_refused(self.run_script("staged"))

        self.assertTrue(
            refusal.startswith(
                "refused: leak check: committed text points outside this project:\n"
                f"  notes.md:1: outside path {TILDE}/outside/x (fix: remove it"
            ),
            refusal,
        )

    def test_it_ignores_a_leak_only_in_the_working_tree(self):
        self.staged_and_working_tree("clean\n", f"see {TILDE}/outside/x\n")

        result = self.run_script("staged")

        self.assert_passes(result)
        self.assertEqual(result.stdout, f"leak check found nothing staged in proto at {self.proto}\n")

    def test_file_names_the_hook_passes_are_ignored_and_the_whole_index_is_searched(self):
        self.repo(self.proto, "see owner/secret\n", name="a.md")
        (self.proto / "b.md").write_text("clean\n")
        self.git(self.proto, "add", "b.md")

        refusal = self.assert_refused(self.run_script("staged", "b.md"))

        self.assertIn("a.md:1: private repo owner/secret", refusal)

    def test_in_a_linked_worktree_it_searches_that_worktrees_index(self):
        worktree = self.linked_worktree(
            self.proto, self.user / "elsewhere" / "fix-7", f"see {TILDE}/outside/x\n"
        )

        refusal = self.assert_refused(self.run_script("staged", cwd=worktree))

        self.assertIn(f"notes.md:1: outside path {TILDE}/outside/x", refusal)

    def test_a_private_project_is_skipped_with_a_message(self):
        self.repo(self.site, "see owner/secret and owner/home\n")

        result = self.run_script("staged", "notes.md", cwd=self.site)

        self.assert_passes(result)
        self.assertEqual(
            result.stdout,
            f"leak check skipped staged in site at {self.site}: the project is private, so it has"
            " nothing to check\n",
        )


if __name__ == "__main__":
    unittest.main()
