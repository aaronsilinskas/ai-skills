"""finish.sh, run whole against real git with a bare repo as origin and a stub gh."""

import unittest

from real_git import RealGitCase

BRANCH = "fix-9-add-greeting"
SPEC_BRANCH = "spec-25"
PR = 12


class FinishCase(RealGitCase):
    def merge_on_origin(self, branch: str, delete: bool = True) -> None:
        """Merges origin's *branch* into origin's main from another clone, as GitHub
        merging the PR does, and deletes the remote branch when *delete*."""
        other = self.tmp / "other"
        if not other.exists():
            self.clone("other")
        self.git("-C", other, "fetch", "-q", "origin")
        self.git("-C", other, "checkout", "-q", "-B", "main", "origin/main")
        self.git("-C", other, "merge", "-q", "--no-ff", "-m", f"Merge {branch}", f"origin/{branch}")
        self.git("-C", other, "push", "-q", "origin", "main")
        if delete:
            self.git("-C", other, "push", "-q", "origin", "--delete", branch)

    def head(self, repo, ref="HEAD") -> str:
        return self.git("-C", repo, "rev-parse", ref).strip()

    def short(self, commit: str) -> str:
        return self.git("-C", self.origin, "rev-parse", "--short", commit).strip()

    def has_ref(self, ref: str) -> bool:
        return bool(self.git("-C", self.checkout, "for-each-ref", ref).strip())

    def assert_refused(self, result, kind):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"refused: {kind}", result.stderr)


class FinishingATicket(FinishCase):
    def setUp(self):
        super().setUp()
        self.ticket = self.add_worktree(BRANCH, "origin/main")
        self.ticket_head = self.commit(self.ticket, "greeting.txt", "hello\n")
        self.git("-C", self.ticket, "push", "-q", "origin", BRANCH)
        self.git("-C", self.checkout, "fetch", "-q", "origin")

    def finish(self):
        return self.run_script("finish.sh", self.ticket)

    def assert_ticket_kept(self):
        self.assertEqual(self.worktrees(), [self.checkout, self.ticket])
        self.assertTrue(self.has_ref(f"refs/heads/{BRANCH}"))

    def test_removes_the_worktree_and_branch_prunes_and_fast_forwards_one_line_each(self):
        old = self.head(self.checkout)
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.worktrees(), [self.checkout])
        self.assertFalse(self.has_ref(f"refs/heads/{BRANCH}"))
        self.assertFalse(self.has_ref(f"refs/remotes/origin/{BRANCH}"))
        new = self.head(self.origin, "refs/heads/main")
        self.assertEqual(self.head(self.checkout), new)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                f"PR #{PR} is merged: https://github.com/owner/proto/pull/{PR}",
                f"{BRANCH} head matches the merged PR's head {self.ticket_head}",
                "worktree is clean",
                f"removed worktree {self.ticket}",
                f"deleted local branch {BRANCH}",
                f"pruned the stale remote-tracking ref origin/{BRANCH}",
                f"fast-forwarded main from {self.short(old)} to {self.short(new)}",
            ],
        )

    def test_keeps_the_remote_tracking_ref_while_origin_still_has_the_branch(self):
        self.merge_on_origin(BRANCH, delete=False)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.has_ref(f"refs/remotes/origin/{BRANCH}"))
        self.assertIn(f"origin still has {BRANCH}, so origin/{BRANCH} was kept", result.stdout)

    def test_an_open_pr_is_refused_and_nothing_removed(self):
        self.set_prs(BRANCH, (PR, "OPEN", self.ticket_head))

        result = self.finish()

        self.assert_refused(result, "unmerged PR")
        self.assertIn("OPEN", result.stderr)
        self.assert_ticket_kept()

    def test_a_branch_with_no_pr_is_refused(self):
        result = self.finish()

        self.assert_refused(result, "no PR")
        self.assert_ticket_kept()

    def test_a_merged_pr_counts_even_when_a_newer_pr_from_the_branch_is_open(self):
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR + 1, "OPEN", self.ticket_head), (PR, "MERGED", self.ticket_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.worktrees(), [self.checkout])

    def test_a_head_the_merged_pr_built_on_is_removed_after_fetching_the_prs_head(self):
        # The PR gained a commit on GitHub ("Update branch") that the local branch lacks.
        pr_head = self.push_from_other(BRANCH, "update.txt", "from GitHub\n")
        self.git("-C", self.tmp / "other", "push", "-q", "origin", f"{pr_head}:refs/pull/{PR}/head")
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", pr_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("is an ancestor of the merged PR's head", result.stdout)
        self.assertEqual(self.worktrees(), [self.checkout])

    def test_a_head_with_commits_the_merged_pr_lacks_is_refused(self):
        self.merge_on_origin(BRANCH)
        merged_head = self.ticket_head
        self.git("-C", self.origin, "update-ref", f"refs/pull/{PR}/head", merged_head)
        self.commit(self.ticket, "extra.txt", "not in the PR\n")
        self.set_prs(BRANCH, (PR, "MERGED", merged_head))

        result = self.finish()

        self.assert_refused(result, "unmerged commits")
        self.assert_ticket_kept()

    def test_a_head_that_differs_is_refused_when_origin_lacks_the_prs_head(self):
        pr_head = self.push_from_other(BRANCH, "update.txt", "from GitHub\n")
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", pr_head))

        result = self.finish()

        self.assert_refused(result, "no PR head")
        self.assert_ticket_kept()

    def test_a_head_git_cannot_compare_with_the_prs_head_is_refused(self):
        self.merge_on_origin(BRANCH)
        self.git("-C", self.origin, "update-ref", f"refs/pull/{PR}/head", self.ticket_head)
        self.set_prs(BRANCH, (PR, "MERGED", "f" * 40))

        result = self.finish()

        self.assert_refused(result, "no PR head")
        self.assert_ticket_kept()

    def test_a_head_the_merged_pr_built_on_is_refused_while_the_worktree_is_dirty(self):
        pr_head = self.push_from_other(BRANCH, "update.txt", "from GitHub\n")
        self.git("-C", self.tmp / "other", "push", "-q", "origin", f"{pr_head}:refs/pull/{PR}/head")
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", pr_head))
        (self.ticket / "draft.txt").write_text("unsaved\n")

        result = self.finish()

        self.assert_refused(result, "uncommitted changes")
        self.assert_ticket_kept()

    def test_prunes_only_this_branchs_remote_tracking_ref(self):
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))
        other = "refs/remotes/origin/fix-8-other"
        self.git("-C", self.checkout, "update-ref", other, self.ticket_head)

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.has_ref(other))

    def test_uncommitted_changes_are_refused(self):
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))
        (self.ticket / "draft.txt").write_text("unsaved\n")

        result = self.finish()

        self.assert_refused(result, "uncommitted changes")
        self.assert_ticket_kept()

    def test_a_hook_that_runs_from_the_worktree_is_refused_naming_the_reinstall(self):
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))
        hook = self.install_hook(self.ticket / ".venv" / "bin" / "python")
        written = hook.read_text()

        result = self.finish()

        self.assert_refused(result, "pre-commit hook")
        self.assertIn("pre-commit install", result.stderr)
        self.assert_ticket_kept()
        self.assertEqual(hook.read_text(), written)

    def test_a_hook_installed_from_the_main_checkout_lets_it_remove_the_worktree(self):
        self.merge_on_origin(BRANCH)
        self.set_prs(BRANCH, (PR, "MERGED", self.ticket_head))
        hook = self.install_hook(self.checkout / ".venv" / "bin" / "python")
        written = hook.read_text()

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.worktrees(), [self.checkout])
        self.assertEqual(hook.read_text(), written)

    def test_the_main_checkout_itself_is_refused(self):
        result = self.run_script("finish.sh", self.checkout)

        self.assert_refused(result, "not a worktree")
        self.assert_ticket_kept()


class FinishingASpec(FinishCase):
    def setUp(self):
        super().setUp()
        other = self.clone("other")
        self.git("-C", other, "checkout", "-q", "-b", SPEC_BRANCH)
        self.spec_head = self.commit(other, "feature.txt", "spec work\n")
        self.git("-C", other, "push", "-q", "origin", SPEC_BRANCH)
        self.git("-C", self.checkout, "fetch", "-q", "origin")
        self.git("-C", self.checkout, "branch", "-q", SPEC_BRANCH, f"origin/{SPEC_BRANCH}")

    def finish(self):
        return self.run_script("finish.sh", SPEC_BRANCH, cwd=self.checkout)

    def merged(self):
        self.merge_on_origin(SPEC_BRANCH)
        self.set_prs(SPEC_BRANCH, (PR, "MERGED", self.spec_head))

    def test_deletes_the_local_branch_prunes_its_stale_tracking_ref_and_fast_forwards(self):
        self.merged()

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))
        self.assertFalse(self.has_ref(f"refs/remotes/origin/{SPEC_BRANCH}"))
        self.assertEqual(self.head(self.checkout), self.head(self.origin, "refs/heads/main"))
        self.assertIn(f"deleted local branch {SPEC_BRANCH}", result.stdout)

    def test_runs_from_any_folder_inside_the_main_checkout(self):
        self.merged()
        (self.checkout / "docs").mkdir()

        result = self.run_script("finish.sh", SPEC_BRANCH, cwd=self.checkout / "docs")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))

    def test_an_unmerged_pr_is_refused(self):
        for state in ("OPEN", "CLOSED"):
            with self.subTest(state=state):
                self.set_prs(SPEC_BRANCH, (PR, state, self.spec_head))

                result = self.finish()

                self.assert_refused(result, "unmerged PR")
                self.assertTrue(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))

    def test_a_local_branch_behind_the_merged_prs_head_is_deleted_after_fetching_it(self):
        # The PR gained a commit on GitHub that the local branch lacks.
        pr_head = self.push_from_other(SPEC_BRANCH, "update.txt", "from GitHub\n")
        self.git("-C", self.tmp / "other", "push", "-q", "origin", f"{pr_head}:refs/pull/{PR}/head")
        self.merge_on_origin(SPEC_BRANCH)
        self.set_prs(SPEC_BRANCH, (PR, "MERGED", pr_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("is an ancestor of the merged PR's head", result.stdout)
        self.assertFalse(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))

    def test_a_local_branch_with_commits_the_merged_pr_lacks_is_kept(self):
        self.merged()
        self.git("-C", self.origin, "update-ref", f"refs/pull/{PR}/head", self.spec_head)
        self.git("-C", self.checkout, "switch", "-q", SPEC_BRANCH)
        self.commit(self.checkout, "extra.txt", "not in the PR\n")
        self.git("-C", self.checkout, "switch", "-q", "main")

        result = self.finish()

        self.assert_refused(result, "unmerged commits")
        self.assertTrue(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))

    def test_a_branch_checked_out_somewhere_is_refused(self):
        self.merged()
        path = self.tmp / "spec-checkout"
        self.git("-C", self.checkout, "worktree", "add", "-q", path, SPEC_BRANCH)

        result = self.finish()

        self.assert_refused(result, "checked out")
        self.assertIn(str(path), result.stderr)
        self.assertTrue(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))

    def test_without_a_local_branch_it_says_so_and_still_prunes(self):
        self.merged()
        self.git("-C", self.checkout, "branch", "-q", "-D", SPEC_BRANCH)

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"no local {SPEC_BRANCH} to delete", result.stdout)
        self.assertFalse(self.has_ref(f"refs/remotes/origin/{SPEC_BRANCH}"))


    def test_keeps_the_tracking_ref_while_origin_still_has_the_branch(self):
        self.merge_on_origin(SPEC_BRANCH, delete=False)
        self.set_prs(SPEC_BRANCH, (PR, "MERGED", self.spec_head))

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.has_ref(f"refs/remotes/origin/{SPEC_BRANCH}"))

    def test_a_failed_branch_delete_leaves_the_steps_done_printed_above_the_error(self):
        self.merged()
        # A held ref lock makes git refuse to delete the branch.
        (self.checkout / ".git" / "refs" / "heads" / f"{SPEC_BRANCH}.lock").write_text("")

        result = self.finish()

        self.assertEqual(result.returncode, 1)
        self.assertIn(f"PR #{PR} is merged", result.stdout)
        self.assertIn("error:", result.stderr)
        self.assertNotIn("pruned", result.stdout)
        self.assertTrue(self.has_ref(f"refs/remotes/origin/{SPEC_BRANCH}"))

    def test_an_unreachable_origin_is_refused_before_any_change(self):
        self.merged()
        # gh still answers from the stub; only git's origin is gone.
        self.git("-C", self.checkout, "remote", "set-url", "origin", self.tmp / "gone.git")

        result = self.finish()

        self.assert_refused(result, "origin unreachable")
        self.assertTrue(self.has_ref(f"refs/heads/{SPEC_BRANCH}"))


class FastForwardingTheMainCheckout(FinishCase):
    """finish fast-forwards the main checkout only on the default branch and only when
    the fast-forward is clean; otherwise it says why and names the manual command, and
    still succeeds, since the cleanup before it is done."""

    def setUp(self):
        super().setUp()
        self.git("-C", self.checkout, "push", "-q", "origin", f"main:{SPEC_BRANCH}")
        self.git("-C", self.checkout, "fetch", "-q", "origin")
        self.set_prs(SPEC_BRANCH, (PR, "MERGED", self.head(self.checkout)))
        self.old = self.head(self.checkout, "main")

    def finish(self):
        return self.run_script("finish.sh", SPEC_BRANCH, cwd=self.checkout)

    def assert_skipped(self, result, reason):
        self.assertEqual(result.returncode, 0, result.stderr)
        last = result.stdout.splitlines()[-1]
        self.assertTrue(last.startswith("skipped fast-forwarding the main checkout's main: "), last)
        self.assertIn(reason, last)
        self.assertIn(f'`git -C "{self.checkout}" pull --ff-only`', last)

    def test_uncommitted_changes_to_files_the_merge_does_not_touch_survive(self):
        self.push_from_other("main", "feature.txt", "merged\n")
        (self.checkout / ".gitignore").write_text("draft\n")
        (self.checkout / "notes.txt").write_text("todo\n")

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.head(self.checkout), self.head(self.origin, "refs/heads/main"))
        self.assertEqual((self.checkout / ".gitignore").read_text(), "draft\n")
        self.assertEqual((self.checkout / "notes.txt").read_text(), "todo\n")

    def test_an_incoming_change_to_a_locally_modified_file_is_skipped(self):
        self.push_from_other("main", ".gitignore", "merged\n")
        (self.checkout / ".gitignore").write_text("draft\n")

        result = self.finish()

        self.assert_skipped(result, "git refused the merge")
        self.assertEqual(self.head(self.checkout), self.old)
        self.assertEqual((self.checkout / ".gitignore").read_text(), "draft\n")

    def test_an_incoming_file_that_is_untracked_locally_is_skipped(self):
        self.push_from_other("main", "feature.txt", "merged\n")
        (self.checkout / "feature.txt").write_text("local\n")

        result = self.finish()

        self.assert_skipped(result, "feature.txt")
        self.assertEqual(self.head(self.checkout), self.old)
        self.assertEqual((self.checkout / "feature.txt").read_text(), "local\n")

    def test_a_checkout_on_another_branch_is_skipped(self):
        self.git("-C", self.checkout, "switch", "-q", "-c", "spike")
        self.push_from_other("main", "feature.txt", "merged\n")

        result = self.finish()

        self.assert_skipped(result, "on spike, not main")
        self.assertEqual(self.head(self.checkout, "main"), self.old)

    def test_a_detached_checkout_is_skipped(self):
        self.git("-C", self.checkout, "switch", "-q", "--detach")
        self.push_from_other("main", "feature.txt", "merged\n")

        result = self.finish()

        self.assert_skipped(result, "not on a branch")
        self.assertEqual(self.head(self.checkout, "main"), self.old)

    def test_a_default_branch_with_local_commits_is_skipped(self):
        ahead = self.commit(self.checkout, "local.txt", "unpushed\n")
        self.push_from_other("main", "feature.txt", "merged\n")

        result = self.finish()

        self.assert_skipped(result, "1 local commit(s) origin/main lacks")
        self.assertEqual(self.head(self.checkout), ahead)

    def test_an_unreadable_default_branch_is_skipped(self):
        self.git("-C", self.origin, "symbolic-ref", "HEAD", "refs/heads/gone")

        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        last = result.stdout.splitlines()[-1]
        self.assertTrue(last.startswith("skipped fast-forwarding the main checkout's"), last)
        self.assertEqual(self.head(self.checkout), self.old)

    def test_a_checkout_already_at_origin_says_it_is_up_to_date(self):
        result = self.finish()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines()[-1], "main is already up to date with origin/main"
        )


if __name__ == "__main__":
    unittest.main()
