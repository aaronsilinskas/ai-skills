"""The Claude Code hook: the one allowed form of a guarded command, its checks, and the blocks."""

import json
import subprocess
import sys
import unittest

from leak_home import SCRIPTS, TILDE, LeakHomeTest

LEAK = f"see {TILDE}/dev/elsewhere"


class HookTest(LeakHomeTest):
    """The hook in the fixture home: ``CLAUDE_PROJECT_DIR`` names it, and ``LEAK_CHECK_HOME`` is
    unset, as when the home's settings run the hook. The session's folder is the home."""

    def setUp(self) -> None:
        super().setUp()
        for project in (self.proto, self.site):
            self.repo(project, "clean\n")
            self.git(project, "commit", "-q", "-m", "init")
            self.git(project, "remote", "add", "origin", str(self.tmp / "origin.git"))

    def hook(self, command: str, payload: str | None = None, script=SCRIPTS / "hook.py"):
        data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.tmp)}
        return subprocess.run(
            [sys.executable, "-I", str(script)],
            input=json.dumps(data) if payload is None else payload,
            capture_output=True,
            text=True,
            cwd=self.home,
            env=self.env(LEAK_CHECK_HOME="", CLAUDE_PROJECT_DIR=str(self.home)),
        )

    def assert_passes(self, command: str) -> None:
        result = self.hook(command)
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_blocked(self, command: str, reason: str = "") -> str:
        result = self.hook(command)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("leak-check hook: blocked", result.stderr)
        self.assertIn(reason, result.stderr)
        return result.stderr

    def stage(self, project, text: str, name: str = "notes.md") -> None:
        (project / name).write_text(text + "\n")
        self.git(project, "add", name)

    def file(self, text: str) -> str:
        path = self.tmp / "body.md"
        path.write_text(text + "\n")
        return str(path)


class AllowedFormTest(HookTest):
    def test_a_commit_staging_a_leak_in_a_public_project_is_blocked_with_the_findings(self):
        self.stage(self.proto, LEAK)

        refusal = self.assert_blocked(f"git -C {self.proto} commit -m 'Add notes'")

        self.assertIn(f"notes.md:1: outside path {TILDE}/dev/elsewhere", refusal)

    def test_a_clean_commit_passes(self):
        self.stage(self.proto, "more")

        self.assert_passes(f'git -C {self.proto} commit -q -m "Add notes" -m "Why: tidy."')

    def test_a_commit_message_that_leaks_is_blocked(self):
        self.stage(self.proto, "more")
        message = self.file(LEAK)
        for command in (f"git -C {self.proto} commit -m '{LEAK}'", f"git -C {self.proto} commit -F {message}",
                        f"git -C {self.proto} commit --message='{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "text script refused")

    def test_a_commit_with_all_checks_the_working_tree(self):
        (self.proto / "notes.md").write_text(LEAK + "\n")

        self.assert_blocked(f"git -C {self.proto} commit -a -m x", "checkout script refused")

    def test_a_private_project_passes_unchecked(self):
        self.stage(self.site, LEAK)

        self.assert_passes(f"git -C {self.site} commit -m '{LEAK}'")

    def test_a_push_whose_tracked_files_leak_is_blocked_and_a_clean_one_passes(self):
        self.assert_passes(f"git -C {self.proto} push -u origin main")
        self.assert_blocked(f"git -C {self.proto} push", "name a remote")
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")

        self.assert_blocked(f"git -C {self.proto} push origin HEAD:main", "checkout script refused")

    def test_tag_and_merge_messages_are_checked(self):
        for verb in (f"tag -a v1 -m '{LEAK}'", f"merge --no-ff -m '{LEAK}' main"):
            with self.subTest(verb=verb):
                self.assert_blocked(f"git -C {self.proto} {verb}", "text script refused")

    def test_a_post_to_a_public_repo_is_checked_for_that_repo_from_any_folder(self):
        refusal = self.assert_blocked(f"gh issue create -R owner/proto --title Fix --body '{LEAK}'")

        self.assertIn(f"outside path {TILDE}/dev/elsewhere", refusal)

    def test_each_text_option_and_a_body_file_is_checked(self):
        body = self.file(LEAK)
        for command in (f"gh pr create -R owner/proto -t '{LEAK}'",
                        f"gh pr comment -R owner/proto 3 --body-file {body}",
                        f"gh pr merge -R owner/proto 3 --subject '{LEAK}'",
                        f"gh issue close -R owner/proto 4 --comment '{LEAK}'",
                        f"gh release create -R owner/proto v1 --notes '{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "text script refused")

    def test_a_pr_revert_is_checked_like_a_pr_create(self):
        self.assert_blocked(f"gh pr revert -R owner/proto 3 --title T --body '{LEAK}'", "text script refused")

    def test_clean_text_to_a_public_repo_passes(self):
        self.assert_passes(f"gh pr create -R owner/proto --title 'Fix it' --body-file {self.file('Why.')}")

    def test_a_post_to_a_private_repo_passes_and_an_unregistered_repo_is_checked_as_public(self):
        self.assert_passes(f"gh issue create -R owner/site -t T -b '{LEAK}'")
        self.assert_blocked(f"gh issue create -R other/tool -t T -b '{LEAK}'", "text script refused")

    def test_literal_dollars_backquotes_and_list_items_in_single_quotes_pass(self):
        self.assert_passes("gh pr comment -R owner/proto 3 --body 'uses `x` and $HOME literally'")
        self.assert_passes("gh pr comment -R owner/proto 3 --body '- a list item'")

    def test_a_push_is_checked_for_the_repo_its_remote_names(self):
        self.stage(self.site, LEAK)
        self.git(self.site, "commit", "-q", "-m", "leak")
        self.git(self.site, "remote", "add", "pub", "git@github.com:owner/proto.git")

        self.assert_passes(f"git -C {self.site} commit -m clean --allow-empty")
        self.assert_blocked(f"git -C {self.site} push pub main", "checkout script refused")


class BypassTest(HookTest):
    """Forms that once let text or a target past the hook, each now blocked or checked."""

    def test_a_push_to_a_remote_whose_push_urls_name_two_targets_is_blocked(self):
        self.stage(self.site, LEAK)
        self.git(self.site, "commit", "-q", "-m", "leak")
        self.git(self.site, "config", "--add", "remote.origin.url", "git@github.com:owner/proto.git")

        self.assert_blocked(f"git -C {self.site} push origin main", "more than one")

    def test_a_push_to_a_remote_with_two_urls_off_github_is_blocked(self):
        self.git(self.proto, "config", "--add", "remote.origin.url", str(self.tmp / "other.git"))

        self.assert_blocked(f"git -C {self.proto} push origin main", "more than one")

    def test_a_remote_with_two_urls_for_one_repo_is_checked_for_that_repo(self):
        self.git(self.proto, "remote", "set-url", "origin", "git@github.com:owner/proto.git")
        self.git(self.proto, "config", "--add", "remote.origin.url", "https://github.com/owner/proto.git")

        self.assert_passes(f"git -C {self.proto} push origin main")
        self.stage(self.proto, LEAK)
        self.git(self.proto, "commit", "-q", "-m", "leak")
        self.assert_blocked(f"git -C {self.proto} push origin main", "checkout script refused")

    def test_a_push_url_that_is_neither_a_local_path_nor_a_github_repo_is_blocked(self):
        for n, url in enumerate(("ssh://git@github.com:22/owner/proto.git", "https://GitHub.com/owner/proto",
                                 "ssh://git@ssh.github.com:443/owner/proto.git")):
            with self.subTest(url=url):
                self.git(self.site, "remote", "set-url", "origin", url)
                self.stage(self.site, LEAK, f"notes{n}.md")
                self.git(self.site, "commit", "-q", "-m", "leak")

                self.assert_blocked(f"git -C {self.site} push origin main", "checkout script refused")
        self.git(self.site, "remote", "set-url", "origin", "git@gh-alias:owner/proto.git")
        self.assert_blocked(f"git -C {self.site} push origin main", "not a GitHub repo or a local path")

    def test_an_unknown_gh_option_and_any_word_after_a_double_dash_is_checked(self):
        for command in (f"gh pr create -R owner/proto -t T -b ok --head '--{LEAK}'",
                        f"gh release create -R owner/proto --notes ok -- '--{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "text script refused")

    def test_a_gh_post_must_name_its_repo_right_after_the_verb(self):
        for command in (f"gh release create --notes-start-tag -R owner/site --notes '{LEAK}'",
                        f"gh pr edit --remove-label -R owner/site 3 --body '{LEAK}'",
                        f"gh pr comment 3 -R owner/site --body '{LEAK}'",
                        f"gh pr comment --repo=owner/site 3 --body '{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "right after")

    def test_a_commit_tag_or_merge_whose_message_the_hook_cannot_read_is_blocked(self):
        self.stage(self.proto, "more")
        for verb in ("commit", "commit --no-edit", "commit --amend --no-edit", "commit --amend",
                     "merge --squash main", "merge main", "merge --no-edit -m x main", "commit --no-edit -m x",
                     "tag -a v1", "tag --annotate v1", "tag -s v1"):
            with self.subTest(verb=verb):
                self.assert_blocked(f"git -C {self.proto} {verb}", "-m")

    def test_a_lightweight_tag_needs_no_message(self):
        self.assert_passes(f"git -C {self.proto} tag v1")

    def test_a_merge_abort_quit_or_continue_with_no_text_passes(self):
        for command in ("git merge --abort", f"git -C {self.proto} merge --abort", f"git -C {self.proto} merge --quit",
                        f"git -C {self.proto} merge --continue"):
            with self.subTest(command=command):
                self.assert_passes(command)

    def test_a_merge_recovery_with_another_word_or_option_is_held_to_the_merge_form(self):
        for command in (f"git -C {self.proto} merge --abort -m '{LEAK}'", f"git -C {self.proto} merge --continue main",
                        f"git -c core.editor=true -C {self.proto} merge --continue"):
            with self.subTest(command=command):
                self.assert_blocked(command, "the hook")

    def test_a_merge_recovery_chained_to_a_write_is_blocked(self):
        self.assert_blocked(f"git -C {self.proto} merge --abort && git -C {self.proto} push", "one plain command")

    def test_a_fast_forward_merge_needs_no_message(self):
        self.assert_passes(f"git -C {self.proto} merge --ff-only main")

    def test_a_fast_forward_merge_has_its_ref_and_message_checked(self):
        for command in (f"git -C {self.proto} merge --ff-only owner/home",
                        f"git -C {self.proto} merge --ff-only -m '{LEAK}' main"):
            with self.subTest(command=command):
                self.assert_blocked(command, "text script refused")

    def test_a_merge_that_no_ff_overrides_needs_a_message(self):
        self.assert_blocked(f"git -C {self.proto} merge --ff-only --no-ff main", "-m")

    def test_a_release_notes_start_tag_is_text_not_an_asset(self):
        self.assert_passes("gh release create -R owner/proto v9 --notes-start-tag v1 --notes ok")
        self.assert_blocked("gh release create -R owner/proto v9 --notes-start-tag owner/home --notes ok",
                            "text script refused")

    def test_a_gh_option_the_hook_cannot_read_is_blocked_in_its_equals_form(self):
        self.assert_blocked("gh pr create -R owner/proto --fill=true", "--fill")

    def test_an_unknown_gh_option_value_after_an_equals_sign_is_checked(self):
        self.assert_blocked(f"gh release create -R owner/proto v1 --notes ok --target='{LEAK}'",
                            "text script refused")

    def test_ref_names_on_the_command_line_are_checked_as_text(self):
        for verb in ("tag owner/home", "push origin HEAD:owner/home", "merge -m x owner/home"):
            with self.subTest(verb=verb):
                self.assert_blocked(f"git -C {self.proto} {verb}", "text script refused")

    def test_other_gh_verbs_that_send_text_are_blocked(self):
        for command in ("gh issue develop -R owner/proto 3 --name x", "gh workflow run -R owner/proto ci.yml -f a=x",
                        "gh repo rename -R owner/proto other", "gh repo fork owner/proto --fork-name x",
                        "gh issue transfer -R owner/site 3 owner/proto", "gh project copy 1 --title x",
                        "gh variable set -R owner/proto X --body x",
                        "gh repo sync owner/proto --source owner/site --force"):
            with self.subTest(command=command):
                self.assert_blocked(command)


class BlockedShapeTest(HookTest):
    """Every other form of a guarded command is blocked, naming the allowed form."""

    def test_compound_and_expanding_shapes_are_blocked(self):
        p = self.proto
        for command in (
            f"git -C {p} add . && git -C {p} commit -m x", f"git -C {p} commit -m x; true",
            f"git -C {p} push | cat", f"(git -C {p} push)", f"git -C {p} commit -m \"$(cat x)\"",
            f"git -C {p} commit -m \"`cat x`\"", f"git -C {p} commit -m \"$MSG\"",
            f"git -C {p} commit -F - <<'EOF'\nx\nEOF", f"git -C {p} \\\npush",
            f"true\ngit -C {p} push", f"git -C {p} commit -m x *.md", f"git -C {TILDE}/x push",
            "eval git push", "$'\\x67it' push", "g''it push", "x=gi; ${x}t push",
            "GIT_DIR=x git -C /tmp commit -m x", "sudo git push", "xargs git push",
            "uv run bash -c 'git push'", "echo \"pushed: $(git push)\"", "cat <(git push)",
            "/usr/bin/gi? push", "/usr/bin/gi[t] push", "{gi,}t push",
            f"gh issue comment -R owner/proto 5 --body =kaizen",
        ):
            with self.subTest(command=command):
                self.assert_blocked(command, "run it alone, as one plain command")

    def test_a_git_or_gh_write_that_a_wrapper_shell_or_spelling_hides_is_blocked(self):
        p = self.proto
        push = f"git -C {p} push origin main"
        for command in (
            f"env {push}", f"command {push}", f"time {push}", f"LC_ALL=C {push}", f"echo push | xargs git -C {p}",
            f"echo '{push}' | sh", f"bash <<'EOF'\n{push}\nEOF", f"cat <<EOF\n$({push})\nEOF",
            "X='git push'; eval \"$X\"", "X='git push'; sh -c \"$X\"", f"={push}", f"{{git,}} -C {p} push origin main",
            f"echo x #'\n{push}\n'", f"ls *(e:'{push}':)", f"cat =({push})", f"git>x -C {p} push origin main",
            f"{push} &", f"{{ {push}; }}", f"if true; then {push}; fi", f"find . -exec {push} ';'",
            "\"$GH\" pr comment -R owner/proto 3 --body x", f"gh pr -R owner/proto create -b '{LEAK}'",
            f"git -C {p} rebase --exec 'gh pr create -R owner/proto -b x' main",
            f"git -C {p} config alias.p '!gh issue create -R owner/proto -b x'",
            "git -c core.pager='git push' log", f"git -C {p} rebase --exec=git-push main",
            f"git -C {p} pu$'s'h origin main", f"x=; git -C {p} pu${{x}}sh origin main",
            f"git -C {p} {{push,}} origin main", f"git -C {p} pus? origin main", "gh pr cr${x}eate -R owner/proto -b x",
            "G=git; $G $P origin main", "echo push | bash /dev/stdin", "echo push | bash -o pipefail",
            "alias p='git push'", "echo 'git push' | source /dev/stdin",
        ):
            with self.subTest(command=command):
                self.assert_blocked(command)

    def test_a_git_write_in_an_interpreter_or_runner_argument_is_blocked(self):
        push = f"git -C {self.proto} push origin main"
        for command in (f"python3 -c \"import os; os.system('{push}')\"", f"perl -e 'system(\"{push}\")'",
                        f"watch -n1 '{push}'", f"ssh localhost '{push}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "the hook allows only")

    def test_git_without_an_absolute_dash_c_path_is_blocked(self):
        for command in ("git commit -m x", "git push", "cd /tmp && git push", "git -C proto push",
                        f"git -C {self.tmp}/missing push", f"git -C {self.proto} -c alias.p=push p",
                        f"git -C {self.proto} send-pack origin", "git-push",
                        f"git -C {self.proto} submodule foreach 'git commit -am x && git push'",
                        f"git -C {self.proto} lfs push origin main", f"git -C {self.proto} config alias.p push",
                        f"git -C {self.proto} rebase --exec 'git push' main",
                        "git fetch --upload-pack='sh -c \"git push\"'", "git grep -O'git push' x"):
            with self.subTest(command=command):
                self.assert_blocked(command)

    def test_git_options_outside_the_allowed_list_are_blocked(self):
        for verb in ("commit -am x", "commit -qm x", "commit --mess x", "commit -m x --trailer y",
                     "commit -m x notes.md", "commit -F /dev/stdin", "commit -F missing.txt",
                     "push git@github.com:owner/proto.git HEAD:main", "push --repo=x", "push ../other"):
            with self.subTest(verb=verb):
                self.assert_blocked(f"git -C {self.proto} {verb}")

    def test_gh_posts_outside_the_allowed_form_are_blocked(self):
        for command in (
            f"gh pr create -t T -b '{LEAK}'", "gh issue comment -R '$REPO' 3 -b x",
            "gh pr comment -R owner/site https://github.com/owner/proto/pull/3 -b x",
            "gh pr create -R owner/proto --fill", "gh pr comment -R owner/proto 3 -F -",
            "gh pr comment -R owner/proto 3 -bhidden", "gh gist create x.md",
            "gh label create x -R owner/proto --description y", "gh repo create owner/x --push",
            "gh api -X POST repos/owner/proto/issues -f body=x", "gh api graphql -f query='mutation {}'",
            "gh api repos/owner/proto/contents/x -X PUT -f content=eA==",
            "gh api repos/owner/proto/issues/1/comments -fbody=x",
            "gh api -X GET -X POST repos/owner/proto/issues/1/comments -f body=x",
            "gh api -X POST repos/owner/proto/issues/1/comments -f body=x -H 'X-A: -X GET'",
            "gh release create -R owner/proto v1 --notes ok ./private.tar",
            "gh pr comment --body -R owner/site 12", "gh alias set p 'pr create'",
        ):
            with self.subTest(command=command):
                self.assert_blocked(command)


class PassThroughTest(HookTest):
    def test_commands_with_no_guarded_verb_pass_unchecked(self):
        for command in ("ls -la", "git status && git diff", "git add -A", "git log --oneline",
                        "gh pr view 3 --json body", "gh issue list --label ready-for-agent",
                        "grep -n commit notes.md", "uv run pytest -q", "cd \"$HOME\" && ls",
                        "gh api repos/owner/proto/issues/4/comments",
                        "gh api -X GET search/issues -f q=x", f"git -C {self.proto} log --grep push",
                        "git log --grep=commit", "git merge-base main HEAD", "git grep -n 'git push'",
                        "grep -rn 'git commit' docs"):
            with self.subTest(command=command):
                self.assert_passes(command)

    def test_a_guarded_word_that_is_not_a_git_or_gh_write_passes(self):
        p = self.proto
        for command in (
            "grep -rn 'git push' docs | head", "echo \"run git commit when done\" && git status",
            "gh issue view 3 -R owner/proto --json labels --jq '.labels[] | .name'",
            f"git -C {p} switch -c develop", f"git -C {p} branch sync", f"git -C {p} checkout copy",
            "cd \"$HOME\" && npx skills add owner/proto --skill auto-merge -y",
            f"git -C {p} add scripts/auto-merge.py",
            f"cat > {self.tmp}/notes.txt <<'EOF'\ngit push and gh pr create\nEOF",
        ):
            with self.subTest(command=command):
                self.assert_passes(command)

    def test_reads_chained_or_piped_pass(self):
        for command in ("gh issue view 3 -R owner/proto | grep label", f"cd {self.proto} && git log --grep push",
                        f"git -C {self.proto} status && git -C {self.proto} diff | grep commit",
                        "gh pr list -R owner/proto --json number,title | grep -i merge",
                        "cd \"$(git rev-parse --show-toplevel)\" && git status",
                        "gh pr view $(git branch --show-current) -R owner/proto"):
            with self.subTest(command=command):
                self.assert_passes(command)

    def test_a_command_with_a_variable_glob_or_script_that_runs_no_git_or_gh_write_passes(self):
        for command in ("mv \"$a\" \"$b\"", "ls *.md", "bash scripts/check.sh 2>&1 | tail -5"):
            with self.subTest(command=command):
                self.assert_passes(command)

    def test_a_long_command_is_parsed_in_time(self):
        command = f"git -C {self.proto} commit -m x " + "a" * 50000 + "$"

        self.assert_blocked(command, "not one plain command")

    def test_input_that_is_not_json_is_blocked(self):
        result = self.hook("", payload="not json")

        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
