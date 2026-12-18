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

    def hook(self, command: str, payload: str | None = None):
        data = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.tmp)}
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "hook.py")],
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
                        f"gh pr comment 3 -R owner/proto --body-file {body}",
                        f"gh pr merge 3 -R owner/proto --subject '{LEAK}'",
                        f"gh issue close 4 -R owner/proto --comment '{LEAK}'",
                        f"gh release create v1 -R owner/proto --notes '{LEAK}'"):
            with self.subTest(command=command):
                self.assert_blocked(command, "text script refused")

    def test_clean_text_to_a_public_repo_passes(self):
        self.assert_passes(f"gh pr create -R owner/proto --title 'Fix it' --body-file {self.file('Why.')}")

    def test_a_post_to_a_private_repo_passes_and_an_unregistered_repo_is_checked_as_public(self):
        self.assert_passes(f"gh issue create -R owner/site -t T -b '{LEAK}'")
        self.assert_blocked(f"gh issue create -R other/tool -t T -b '{LEAK}'", "text script refused")

    def test_literal_dollars_backquotes_and_list_items_in_single_quotes_pass(self):
        self.assert_passes("gh pr comment 3 -R owner/proto --body 'uses `x` and $HOME literally'")
        self.assert_passes("gh pr comment 3 -R owner/proto --body '- a list item'")

    def test_a_push_is_checked_for_the_repo_its_remote_names(self):
        self.stage(self.site, LEAK)
        self.git(self.site, "commit", "-q", "-m", "leak")
        self.git(self.site, "remote", "add", "pub", "git@github.com:owner/proto.git")

        self.assert_passes(f"git -C {self.site} commit -m clean --allow-empty")
        self.assert_blocked(f"git -C {self.site} push pub main", "checkout script refused")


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
            f"gh issue comment 5 -R owner/proto --body =kaizen",
        ):
            with self.subTest(command=command):
                self.assert_blocked(command, "run it alone, as one plain command")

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
            f"gh pr create -t T -b '{LEAK}'", "gh issue comment 3 -R '$REPO' -b x",
            "gh pr comment https://github.com/owner/proto/pull/3 -R owner/site -b x",
            "gh pr create -R owner/proto --fill", "gh pr comment 3 -R owner/proto -F -",
            "gh pr comment 3 -R owner/proto -bhidden", "gh gist create x.md",
            "gh label create x -R owner/proto --description y", "gh repo create owner/x --push",
            "gh api -X POST repos/owner/proto/issues -f body=x", "gh api graphql -f query='mutation {}'",
            "gh api repos/owner/proto/contents/x -X PUT -f content=eA==",
            "gh api repos/owner/proto/issues/1/comments -fbody=x",
            "gh api -X GET -X POST repos/owner/proto/issues/1/comments -f body=x",
            "gh api -X POST repos/owner/proto/issues/1/comments -f body=x -H 'X-A: -X GET'",
            "gh release create v1 -R owner/proto --notes ok ./private.tar",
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

    def test_a_long_command_is_parsed_in_time(self):
        command = f"git -C {self.proto} commit -m x " + "a" * 50000 + "$"

        self.assert_blocked(command, "not one plain command")

    def test_input_that_is_not_json_is_blocked(self):
        result = self.hook("", payload="not json")

        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
