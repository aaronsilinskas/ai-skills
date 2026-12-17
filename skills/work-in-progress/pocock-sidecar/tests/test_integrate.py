"""integrate.sh, run whole against real git with a bare repo as origin."""

import unittest

from real_git import RealGitCase

SPEC = 25
TARGET = f"spec-{SPEC}"
BRANCH = f"{TARGET}-fix-7-add-greeting"


class IntegrateCase(RealGitCase):
    def setUp(self):
        super().setUp()
        self.git("-C", self.checkout, "push", "-q", "origin", f"main:{TARGET}")
        self.git("-C", self.checkout, "fetch", "-q", "origin")
        self.ticket = self.add_worktree(BRANCH, f"origin/{TARGET}")
        self.commit(self.ticket, "greeting.txt", "hello\n")

    def integrate(self, check="test ! -e FAIL"):
        return self.run_script("integrate.sh", self.ticket, SPEC, check)

    def assert_refused(self, result, kind):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"refused: {kind}", result.stderr)

    def assert_ticket_kept(self):
        self.assertEqual(self.worktrees(), [self.checkout, self.ticket])
        self.assertTrue(self.git("-C", self.checkout, "branch", "--list", BRANCH).strip())


class Integrating(IntegrateCase):
    def test_pushes_a_no_ff_merge_naming_the_ticket_and_leaves_no_worktree_or_branch(self):
        result = self.integrate()

        self.assertEqual(result.returncode, 0, result.stderr)
        tip = f"refs/heads/{TARGET}"
        self.assertEqual(self.git("-C", self.origin, "show", f"{tip}:greeting.txt"), "hello\n")
        parents = self.git("-C", self.origin, "rev-list", "--parents", "-n", "1", tip).split()
        self.assertEqual(len(parents), 3, "a --no-ff merge commit has two parents")
        subject = self.git("-C", self.origin, "log", "-1", "--format=%s", tip).strip()
        self.assertEqual(subject, f"Integrate {BRANCH} into {TARGET}")
        self.assertEqual(self.worktrees(), [self.checkout])
        self.assertFalse(self.git("-C", self.checkout, "branch", "--list", BRANCH).strip())

    def test_never_pushes_the_ticket_branch(self):
        self.integrate()

        self.assertFalse(self.git("-C", self.origin, "branch", "--list", BRANCH).strip())

    def test_prints_one_line_per_completed_step(self):
        result = self.integrate()

        out = result.stdout
        for line in (
            "worktree is clean",
            f"1 commit(s) ahead of origin/{TARGET}",
            "fetched origin",
            f"merged {BRANCH} into origin/{TARGET}",
            "check passed: test ! -e FAIL",
            f"pushed the merge to {TARGET}",
            f"removed worktree {self.ticket}",
            f"deleted local branch {BRANCH}",
        ):
            self.assertIn(line, out)

    def test_merges_into_origins_tip_as_fetched_not_the_clones_stale_copy(self):
        moved = self.push_from_other(TARGET, "other.txt", "pushed meanwhile\n")

        result = self.integrate()

        self.assertEqual(result.returncode, 0, result.stderr)
        first_parent = self.git("-C", self.origin, "rev-parse", f"{TARGET}^1").strip()
        self.assertEqual(first_parent, moved)

    def test_the_check_runs_from_the_scratch_worktrees_root_on_the_merged_result(self):
        # Only the merge holds both the ticket's file and the one pushed to origin meanwhile.
        self.push_from_other(TARGET, "other.txt", "pushed meanwhile\n")

        result = self.integrate(check="test -f greeting.txt && test -f other.txt")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Integrate", self.git("-C", self.origin, "log", "-1", "--format=%s", TARGET))

    def test_none_skips_the_check_and_says_so(self):
        result = self.integrate(check="none")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipped the check", result.stdout)
        self.assertEqual(self.worktrees(), [self.checkout])

    def test_a_hook_installed_from_the_main_checkout_lets_it_remove_the_worktree(self):
        hook = self.install_hook(self.checkout / ".venv" / "bin" / "python")
        written = hook.read_text()

        result = self.integrate()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.worktrees(), [self.checkout])
        self.assertEqual(hook.read_text(), written)


class RefusingBeforeAnyChange(IntegrateCase):
    def assert_nothing_changed(self, before):
        self.assertEqual(self.remote_tip(TARGET), before)
        self.assert_ticket_kept()

    def test_uncommitted_changes_are_refused_listing_them(self):
        (self.ticket / "draft.txt").write_text("unsaved\n")
        before = self.remote_tip(TARGET)

        result = self.integrate()

        self.assert_refused(result, "uncommitted changes")
        self.assertIn("draft.txt", result.stderr)
        self.assert_nothing_changed(before)

    def test_a_branch_with_no_commits_ahead_is_refused(self):
        self.git("-C", self.ticket, "reset", "-q", "--hard", f"origin/{TARGET}")
        before = self.remote_tip(TARGET)

        result = self.integrate()

        self.assert_refused(result, "no commits ahead")
        self.assert_nothing_changed(before)

    def test_a_hook_installed_from_the_ticket_worktree_is_refused_naming_the_reinstall(self):
        hook = self.install_hook(self.ticket / ".venv" / "bin" / "python")
        written = hook.read_text()
        before = self.remote_tip(TARGET)

        result = self.integrate()

        self.assert_refused(result, "pre-commit hook")
        self.assertIn("pre-commit install", result.stderr)
        self.assert_nothing_changed(before)
        self.assertEqual(hook.read_text(), written)

    def test_a_hook_whose_worktree_interpreter_links_out_of_the_worktree_is_refused(self):
        outside = self.tmp / "pyenv-python"
        outside.write_text("")
        self.install_hook(self.venv_python_linked_to(self.ticket / ".venv", outside))

        result = self.integrate()

        self.assert_refused(result, "pre-commit hook")
        self.assert_ticket_kept()

    def test_a_hook_in_a_worktree_venv_linked_from_elsewhere_is_refused(self):
        shared = self.tmp / "shared-venv"
        self.venv_python_linked_to(shared, self.tmp / "pyenv-python")
        (self.ticket / ".venv").symlink_to(shared)
        self.install_hook(self.ticket / ".venv" / "bin" / "python")

        result = self.integrate()

        self.assert_refused(result, "pre-commit hook")
        self.assert_ticket_kept()

    def test_the_main_checkout_is_refused(self):
        self.git("-C", self.checkout, "switch", "-q", "-c", "work")
        self.commit(self.checkout, "work.txt", "not a ticket\n")
        before = self.remote_tip(TARGET)

        result = self.run_script("integrate.sh", self.checkout, SPEC, "none")

        self.assert_refused(result, "not a worktree")
        self.assert_nothing_changed(before)

    def test_missing_arguments_print_the_usage(self):
        result = self.run_script("integrate.sh", self.ticket, SPEC)

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage:", result.stderr)
        self.assert_ticket_kept()


class RefusingAfterTheMerge(IntegrateCase):
    def assert_nothing_pushed(self, before):
        self.assertEqual(self.remote_tip(TARGET), before)
        self.assert_ticket_kept()

    def test_a_conflict_is_refused_naming_its_files_and_leaves_no_scratch_worktree(self):
        moved = self.push_from_other(TARGET, "greeting.txt", "hi there\n")

        result = self.integrate()

        self.assert_refused(result, "conflict")
        self.assertIn("greeting.txt", result.stderr)
        self.assert_nothing_pushed(moved)

    def test_a_failing_check_is_refused_and_leaves_the_integration_branch_unmoved(self):
        self.commit(self.ticket, "FAIL", "the check fails while this file exists\n")
        before = self.remote_tip(TARGET)

        result = self.integrate()

        self.assert_refused(result, "failing check")
        self.assert_nothing_pushed(before)

    def test_a_failing_checks_refusal_ends_with_its_last_lines_in_the_order_written(self):
        # Installer noise on stderr comes first; the real failure is the last line on stdout.
        noise = "i=0; while [ $i -lt 40 ]; do echo installing >&2; i=$((i+1)); done"

        result = self.integrate(check=f"{noise}; echo 'FAILED test_greeting'; exit 1")

        self.assert_refused(result, "failing check")
        self.assertIn("installing\nFAILED test_greeting\n", result.stderr)
        self.assertLessEqual(result.stderr.count("installing"), 30)

    def test_a_push_rejected_because_the_tip_moved_is_refused_as_a_push_race(self):
        # A pre-push hook moves origin's tip after the merge, as a parallel run would.
        self.clone("other")
        hook = self.checkout / ".git" / "hooks" / "pre-push"
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text(
            "#!/bin/sh\nunset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n"
            f"cd '{self.tmp / 'other'}' && git fetch -q origin &&"
            f" git checkout -q -B {TARGET} origin/{TARGET} &&"
            " echo parallel >other.txt && git add other.txt &&"
            " git commit -q -m 'Write other.txt' &&"
            f" git push -q origin {TARGET}\n"
        )
        hook.chmod(0o755)

        result = self.integrate()

        self.assert_refused(result, "push race")
        self.assertIn("rerun", result.stderr)
        subject = self.git("-C", self.origin, "log", "-1", "--format=%s", TARGET).strip()
        self.assertEqual(subject, "Write other.txt")
        self.assert_ticket_kept()


if __name__ == "__main__":
    unittest.main()
