"""The Claude Code hook: which Bash commands it checks, on which target, and what it blocks."""

import json
import subprocess
import sys
import unittest

from leak_home import SCRIPTS, TILDE, LeakHomeTest

LEAK = f"see {TILDE}/dev/elsewhere\n"


class HookTest(LeakHomeTest):
    """The hook in the fixture home: ``CLAUDE_PROJECT_DIR`` names it, and ``LEAK_CHECK_HOME`` is
    unset, as when the home's settings run the hook."""

    def setUp(self) -> None:
        super().setUp()
        self.repo(self.proto, "clean\n")
        self.git(self.proto, "commit", "-q", "-m", "init")
        self.repo(self.site, "clean\n")
        self.git(self.site, "commit", "-q", "-m", "init")

    def hook(self, command: str, cwd=None, payload: str | None = None):
        """The hook's run on *command*, from the session folder *cwd* (default: the home)."""
        data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd or self.home)}
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "hook.py")],
            input=json.dumps(data) if payload is None else payload,
            capture_output=True,
            text=True,
            cwd=self.home,
            env=self.env(LEAK_CHECK_HOME="", CLAUDE_PROJECT_DIR=str(self.home)),
        )

    def assert_blocked(self, result) -> str:
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("leak-check hook: blocked", result.stderr)
        return result.stderr

    def stage(self, project, text: str, name: str = "notes.md") -> None:
        (project / name).write_text(text)
        self.git(project, "add", name)

    def body(self, text: str):
        file = self.tmp / "body.md"
        file.write_text(text)
        return file


class CommitTest(HookTest):
    def test_a_commit_staging_a_leak_in_a_public_project_is_blocked_with_the_findings(self):
        self.stage(self.proto, LEAK)

        refusal = self.assert_blocked(self.hook('git commit -m "Add notes"', cwd=self.proto))

        self.assertIn(f"notes.md:1: outside path {TILDE}/dev/elsewhere", refusal)

    def test_a_clean_commit_passes(self):
        self.stage(self.proto, "more\n")

        self.assertEqual(self.hook("git commit -m x", cwd=self.proto).returncode, 0)

    def test_git_dash_c_on_a_public_project_run_from_the_home_checks_that_project(self):
        self.stage(self.proto, LEAK)

        self.assert_blocked(self.hook(f"git -C {self.proto} commit -m x"))

    def test_cd_before_the_commit_picks_the_target(self):
        self.stage(self.proto, LEAK)

        self.assert_blocked(self.hook(f"cd {self.proto} && git commit -m x"))

    def test_a_commit_after_a_command_that_may_change_the_index_in_the_same_call_is_blocked(self):
        (self.proto / "notes.md").write_text(LEAK)
        for command in ("git add notes.md && git commit -m x", "echo hi > f.md; git commit -m x",
                        "git -C . add -A && git commit -m x"):
            with self.subTest(command=command):
                refusal = self.assert_blocked(self.hook(command, cwd=self.proto))

                self.assertIn("in its own call first", refusal)

    def test_a_commit_after_commands_that_only_read_or_check_passes(self):
        script = SCRIPTS / "checkout.sh"
        command = f"git -C {self.proto} status && sh {script} && git commit -m x && git push"

        result = self.hook(command, cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_commit_inside_sh_dash_c_is_checked(self):
        self.stage(self.proto, LEAK)

        self.assert_blocked(self.hook(f"sh -c 'git -C {self.proto} commit -m x'"))

    def test_a_commit_in_a_private_project_passes_unchecked(self):
        self.stage(self.site, LEAK)

        self.assertEqual(self.hook("git commit -m x", cwd=self.site).returncode, 0)

    def test_a_commit_that_stages_tracked_files_itself_checks_the_working_tree(self):
        (self.proto / "notes.md").write_text(LEAK)
        for command in ("git commit -am x", "git commit -m x notes.md", "git commit --all -m x",
                        "git commit -m x -- notes.md"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_commit_with_message_options_is_not_taken_as_staging_files(self):
        (self.proto / "notes.md").write_text(LEAK)
        (self.proto / "msg.txt").write_text("Message\n")

        result = self.hook('git commit -m "notes.md" --author "a <a@b>" -F msg.txt', cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_commit_in_a_folder_the_hook_cannot_tell_is_blocked(self):
        refusal = self.assert_blocked(self.hook('cd "$TARGET" && git commit -m x'))

        self.assertIn("can't tell which repo", refusal)

    def test_a_commit_in_a_checkout_the_home_does_not_register_is_blocked(self):
        other = self.repo(self.tmp / "other", "clean\n")

        self.assert_blocked(self.hook("git commit -m x", cwd=other))


    def test_a_commit_message_that_leaks_is_blocked(self):
        self.stage(self.proto, "more\n")
        message = self.body(LEAK)
        for command in (f"git commit -m '{LEAK}'", f"git commit -F {message}",
                        f"git commit -m \"$(cat <<'EOF'\nFix\n\n{LEAK}EOF\n)\""):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_clean_message_in_a_quoted_here_document_passes(self):
        self.stage(self.proto, "more\n")
        command = "git commit -m \"$(cat <<'EOF'\nFix it\n\nCo-Authored-By: someone\nEOF\n)\""

        self.assertEqual(self.hook(command, cwd=self.proto).returncode, 0)

    def test_a_target_set_by_git_dir_or_work_tree_is_blocked_as_unknown(self):
        for command in ("GIT_DIR=x/.git git commit -m x", "git --git-dir=x/.git commit -m x",
                        "git --work-tree x commit -m x"):
            with self.subTest(command=command):
                self.assertIn("can't tell", self.assert_blocked(self.hook(command, cwd=self.proto)))

    def test_git_run_through_a_wrapper_or_an_alias_is_blocked(self):
        for command in ("sudo git push", "eval git push", "env -i git push", "xargs git push",
                        "git -c alias.p=push p"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))


class ShellFormTest(HookTest):
    """Shell forms that once hid a commit or push from the hook."""

    def setUp(self) -> None:
        super().setUp()
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")

    def test_each_form_still_checks_the_push(self):
        for command in (
            "git \\\npush",
            "echo '<<true'\ngit push\ntrue",
            "(true);git push",
            "true&&(git push)",
            "if true; then git push; fi",
            f"(cd {self.site}) && git push",
            f"cd {self.site} | true; git push",
            "# a comment\ngit push",
        ):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))


class BypassTest(HookTest):
    """Forms a bypass hunt found, each of which must be checked or blocked."""

    def test_a_message_given_in_a_flag_cluster_or_abbreviated_is_checked(self):
        self.stage(self.proto, "more\n")
        for command in (f"git commit -qm '{LEAK}'", f"git commit -am '{LEAK}'",
                        f"git commit --mess '{LEAK}'", f"git commit -m x --trailer 'Ref: {LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_tag_and_merge_messages_are_checked(self):
        for command in (f"git tag -a v1 -m '{LEAK}'", f"git merge --no-ff -m '{LEAK}' main"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_git_or_gh_inside_a_substitution_is_blocked(self):
        for command in ('url="$(gh pr create -t T -b x)"', 'echo "pushed: $(git push 2>&1)"',
                        "echo `git push`", "cat <(git push)"):
            with self.subTest(command=command):
                self.assertIn("inside $(...)", self.assert_blocked(self.hook(command, cwd=self.proto)))

    def test_a_post_naming_a_pull_request_url_targets_its_repo(self):
        url = "https://github.com/owner/proto/pull/3"
        self.assert_blocked(self.hook(f"gh pr comment {url} --body '{LEAK}'"))

    def test_close_and_reopen_comments_are_checked(self):
        for command in (f"gh issue close 4 --comment '{LEAK}'", f"gh pr close 3 -c '{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_an_unquoted_here_document_the_shell_expands_is_blocked(self):
        command = "gh pr comment 3 --body-file - <<EOF\nsee $HOME/x\nEOF"

        self.assertIn("quote the delimiter", self.assert_blocked(self.hook(command, cwd=self.proto)))

    def test_dev_stdin_is_read_as_stdin(self):
        command = f"git commit -F /dev/stdin <<'EOF'\n{LEAK}EOF"
        self.stage(self.proto, "more\n")

        self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_push_to_a_url_and_gh_repo_create_push_are_checked_or_blocked(self):
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")
        for command in ("git push git@github.com:owner/proto.git HEAD:main",
                        "gh repo create owner/x --public --source=. --push"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_shells_and_wrappers_that_hide_git_are_followed_or_blocked(self):
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")
        for command in ("bash -e -c 'git push'", "bash -o pipefail -c 'git push'",
                        "bash <<'EOF'\ngit push\nEOF", "uv run git push", "=git push",
                        "function p { git push }", "echo $((1<<2))\ngit push",
                        "$'\\x67it' push", "git send-pack origin", "git-push", "ksh -c 'git push'"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_shell_or_interpreter_behind_a_wrapper_is_blocked(self):
        for command in ("uv run bash -c 'git push'", "xargs -I{} sh -c 'git -C {} push'",
                        "env bash -c 'git push'", "find . -exec sh -c 'git push' \\;",
                        "eval \"git commit -m x\"",
                        "python3 -c \"import subprocess; subprocess.run(['git', 'push'])\""):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_literal_dollars_and_backquotes_in_text_pass(self):
        self.stage(self.proto, "more\n")
        for command in (
            "git commit -m \"$(cat <<'EOF'\nUses `foo` and $HOME here\nEOF\n)\"",
            "git commit -m 'use `x` and $y now'",
            "git commit -m \"cost \\$5\"",
        ):
            with self.subTest(command=command):
                result = self.hook(command, cwd=self.proto)

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_commands_that_only_name_git_or_gh_pass(self):
        for command in ("grep -rn git scripts/", "rg -n gh docs", "ls ~/.config/gh/",
                        "cp -R a/git-guardrails b", "python3 -c 'print(1)'", "uv run pytest -q",
                        "cd \"$HOME\" && git log"):
            with self.subTest(command=command):
                result = self.hook(command, cwd=self.proto)

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_here_document_cut_at_its_first_delimiter_is_read_so(self):
        command = f"git commit -m \"$(cat <<'EOF'\nfix\nEOF\ncat notes.md\nEOF\n)\""

        self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_the_last_stdin_redirection_wins(self):
        leak = self.body(LEAK)
        command = f"gh pr comment 3 -F - <<'X' < {leak}\nclean\nX"

        self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_get_with_fields_is_a_read(self):
        result = self.hook("gh api -X GET search/issues -f q=repo:owner/proto", cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_folder_of_an_unknown_user_is_not_a_crash(self):
        result = self.hook("cd ~nosuchuser-leak-check && ls", cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)


class PushTest(HookTest):
    def test_a_push_from_a_public_checkout_whose_tracked_files_leak_is_blocked(self):
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")

        refusal = self.assert_blocked(self.hook(f"git -C {self.proto} push -u origin main"))

        self.assertIn("checkout script refused", refusal)

    def test_a_push_from_a_clean_public_checkout_passes(self):
        self.assertEqual(self.hook("git push", cwd=self.proto).returncode, 0)


class GhTest(HookTest):
    def test_a_post_to_a_public_repo_run_from_the_home_is_checked_for_that_repo(self):
        refusal = self.assert_blocked(
            self.hook(f"gh issue create -R owner/proto --title Fix --body '{LEAK}'")
        )

        self.assertIn(f"outside path {TILDE}/dev/elsewhere", refusal)

    def test_clean_text_to_a_public_repo_passes(self):
        result = self.hook("gh issue comment 4 -R owner/proto --body 'Looks good.'")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_body_file_is_checked(self):
        body = self.body(LEAK)
        for option in (f"--body-file {body}", f"-F {body}", f"--body-file={body}"):
            with self.subTest(option=option):
                self.assert_blocked(self.hook(f"gh pr create --title T {option}", cwd=self.proto))

    def test_a_here_document_on_stdin_is_checked(self):
        command = f"gh pr comment 3 --body-file - <<'EOF'\nIt's done.\n{LEAK}EOF"

        self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_body_file_written_earlier_in_the_same_call_is_blocked(self):
        command = f"cat > b.md <<'EOF'\n{LEAK}EOF\ngh pr create -t T --body-file b.md"

        self.assertIn("in its own call first", self.assert_blocked(self.hook(command, cwd=self.proto)))

    def test_a_body_in_a_quoted_here_document_substitution_is_checked(self):
        command = f"gh pr create -R owner/proto -t T --body \"$(cat <<'EOF'\nWhy\n{LEAK}EOF\n)\""

        self.assert_blocked(self.hook(command))

    def test_a_body_the_shell_would_expand_is_blocked(self):
        for body in ('"$BODY"', '"$(cat b.md)"', "`cat b.md`"):
            with self.subTest(body=body):
                refusal = self.assert_blocked(self.hook(f"gh pr create -t T --body {body}", cwd=self.proto))

                self.assertIn("would expand", refusal)

    def test_stdin_from_a_file_is_checked_and_another_commands_here_document_is_not_used(self):
        self.body(LEAK)
        command = f"true <<X\nclean\nX\ngh pr comment 3 -F - < {self.tmp / 'body.md'}"

        self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_gh_repo_set_by_the_variable_is_the_target(self):
        self.assert_blocked(self.hook(f"GH_REPO=owner/proto gh issue create -t T -b '{LEAK}'"))

    def test_merge_and_release_text_is_checked(self):
        for command in (f"gh pr merge 3 --body '{LEAK}'", f"gh release create v1 --notes '{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_api_writes_in_other_spellings_are_checked_or_blocked(self):
        for command in (
            f"gh api -X POST repos/owner/proto/issues --raw-field=body='{LEAK}'",
            f"gh api https://api.github.com/repos/owner/proto/issues -f body='{LEAK}'",
            "gh api -X PUT repos/owner/proto/contents/x.md -f content=eA==",
            "gh api graphql -f query='mutation { addComment(input: {}) { clientMutationId } }'",
            "gh api -X POST gists -f description=x",
        ):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_a_graphql_query_passes(self):
        result = self.hook("gh api graphql -f query='{ viewer { login } }'", cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_stdin_the_hook_cannot_read_is_blocked(self):
        refusal = self.assert_blocked(self.hook("cat x | gh pr comment 3 -F -", cwd=self.proto))

        self.assertIn("write it to a file", refusal)

    def test_a_post_with_no_repo_targets_the_folder_it_runs_in(self):
        self.assert_blocked(self.hook(f"gh pr review 3 --comment -b '{LEAK}'", cwd=self.proto))

    def test_a_post_to_a_private_repo_passes(self):
        result = self.hook(f"gh issue create -R owner/site -t T -b '{LEAK}'")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_post_to_a_repo_the_home_does_not_register_is_checked_as_public(self):
        self.assert_blocked(self.hook(f"gh issue create -R other/tool -t T -b '{LEAK}'"))

    def test_an_api_write_to_an_issue_endpoint_is_checked(self):
        body = self.body(LEAK)
        for command in (
            f"gh api repos/owner/proto/issues/4/comments -f body='{LEAK}'",
            f"gh api -X PATCH repos/owner/proto/pulls/5 -F body=@{body}",
            f"gh api repos/{{owner}}/{{repo}}/issues --input {body}",
        ):
            with self.subTest(command=command):
                self.assert_blocked(self.hook(command, cwd=self.proto))

    def test_an_api_read_passes(self):
        result = self.hook("gh api repos/owner/proto/issues/4/comments", cwd=self.proto)

        self.assertEqual(result.returncode, 0, result.stderr)


class PassThroughTest(HookTest):
    def test_commands_that_post_and_commit_nothing_pass_without_a_check(self):
        for command in ("ls -la", "git status", "git log --grep commit", "gh pr view 3",
                        'cd "$X" && ls', "echo 'git commit'", "# git push"):
            with self.subTest(command=command):
                result = self.hook(command, cwd=self.tmp)

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_input_that_is_not_json_is_blocked(self):
        self.assert_blocked(self.hook("", payload="not json"))


if __name__ == "__main__":
    unittest.main()
