"""The leak check's rules, run through the ``checkout`` script on a fixture public project."""

import unittest

from leak_home import TILDE, LeakHomeTest


class OutsidePathTest(LeakHomeTest):
    def test_a_tilde_path_outside_the_project_is_refused_naming_file_line_rule_and_fix(self):
        refusal = self.assert_refused(self.check(f"intro\nsee {TILDE}/dev/elsewhere/notes\n"))

        self.assertIn(
            f"notes.md:2: outside path {TILDE}/dev/elsewhere/notes (fix: remove it, write it as a"
            " placeholder such as ~/<dir>/<name>, or add it to leak.allow in the home's"
            " leak-check.toml)",
            refusal,
        )
        self.assertNotIn("register", refusal)

    def test_an_outside_path_is_found_whatever_comes_before_it(self):
        cases = {
            "file URL": ("open file://{user}/private/plans.md", "{user}/private/plans.md"),
            "after @": ("alias @{user}/private/src", "{user}/private/src"),
            "user path after /": ("glued/{user}/private/x", "{user}/private/x"),
            "user path after a letter": ("glued{user}/private/x", "{user}/private/x"),
            "tilde after /": ("glued/{tilde}/private/x", "{tilde}/private/x"),
        }
        for case, (text, path) in cases.items():
            with self.subTest(case):
                text, path = (t.format(user=self.user, tilde=TILDE) for t in (text, path))

                refusal = self.assert_refused(self.check(text + "\n"))

                self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_path_outside_the_project_is_refused_even_when_the_home_registers_it(self):
        cases = {
            "the home root": "{tilde}/dev/home/docs/index.md",
            "another project": "{tilde}/work/site/README.md",
            "another project, absolute": "{user}/work/site",
            "another project's worktree root": "{tilde}/trees/site/fix-3-thing",
            "a sibling of the project": "{tilde}/dev/proto-old/x",
            "under the user's home directory": "{user}/private/plans.md",
            "real folders before a <...> folder": "{tilde}/dev/real/<name>",
            "the user's home directory before a <...> folder": "{user}/<dir>/notes",
        }
        for case, path in cases.items():
            with self.subTest(case):
                path = path.format(user=self.user, tilde=TILDE)

                refusal = self.assert_refused(self.check(f"see {path}\n"))

                self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_placeholder_path_is_not_a_path(self):
        cases = {
            "a <...> folder": "{tilde}/<dir>/example",
            "a <...> folder under one word": "{tilde}/dev/<project>/src/main.py",
            "one word": "{tilde}/dev",
            "one word or none before an ellipsis": "{tilde}/dev/... and {tilde}/... and ~/ hold it",
            "nothing before an ellipsis": "see ~/\u2026 for the path",
        }
        for case, text in cases.items():
            with self.subTest(case):
                self.assert_passes(self.check(text.format(tilde=TILDE) + "\n"))

    def test_an_allowed_path_covers_only_what_is_under_it(self):
        self.write_home_file(f'[leak]\nown = ["owner/home"]\nallow = ["{TILDE}/.tool"]\n')

        refusal = self.assert_refused(self.check(f"{TILDE}/.toolbox/x\n"))

        self.assertIn(f"outside path {TILDE}/.toolbox/x", refusal)

    def test_an_outside_path_naming_a_home_owner_is_reported_once_as_a_path(self):
        refusal = self.assert_refused(self.check(f"see {TILDE}/src/owner/secret\n"))

        self.assertIn(f"outside path {TILDE}/src/owner/secret", refusal)
        self.assertNotIn("private repo", refusal)


class PrivateRepoTest(LeakHomeTest):
    def test_a_repo_of_a_home_owner_that_is_not_a_public_project_is_refused_as_private(self):
        cases = {
            "unregistered, in a link": ("see https://github.com/owner/secret/pull/3", "owner/secret"),
            "unregistered, bare": ("fixed in Owner/Secret#12.", "Owner/Secret"),
            "registered private project": ("see https://github.com/owner/site/issues/2", "owner/site"),
        }
        for case, (text, repo) in cases.items():
            with self.subTest(case):
                refusal = self.assert_refused(self.check(text + "\n"))

                self.assertIn(
                    f"notes.md:1: private repo {repo} (fix: remove it, or add it to leak.allow in"
                    " the home's leak-check.toml)",
                    refusal,
                )
                self.assertNotIn("register", refusal)


class OwnReferenceTest(LeakHomeTest):
    def test_an_own_reference_is_refused_in_a_public_project(self):
        refusal = self.assert_refused(self.check("part of owner/home\n"))

        self.assertIn("notes.md:1: own reference owner/home", refusal)
        self.assertIn("name skills instead of linking the home's files", refusal)


class PassingTextTest(LeakHomeTest):
    def test_text_naming_only_the_project_public_repos_and_third_parties_passes(self):
        cases = {
            "the project's path": "{tilde}/dev/proto/src/main.py",
            "the project's path, absolute": "{user}/dev/proto",
            "the project's worktree root": "{tilde}/trees/proto/fix-3-thing",
            "a registered public project's repo": (
                "owner/proto#4 and https://github.com/owner/proto.git"
            ),
            "third-party owners": "third/party and https://github.com/astral-sh/uv",
            "a public repo before a full stop": "ends with owner/proto.",
            "tilde in a regex": "s.replace(/~~/g, '').replace(/~(.*?)~/g, '$1')",
        }
        for case, text in cases.items():
            with self.subTest(case):
                text = text.format(user=self.user, tilde=TILDE)

                result = self.check(text + "\n")

                self.assert_passes(result)
                self.assertIn("leak check found nothing in proto at", result.stdout)

    def test_paths_and_repos_the_home_allows_pass(self):
        allow = f'"{TILDE}/.tool", "{self.user}/Library/Tool", "owner/archived"'
        self.write_home_file(f'[leak]\nown = ["owner/home"]\nallow = [{allow}]\n')
        text = (
            f"{TILDE}/.tool/settings.json, {self.user}/Library/Tool/x and github.com/owner/archived\n"
        )

        self.assert_passes(self.check(text))

    def test_a_clean_checkout_passes(self):
        self.assert_passes(self.check("nothing to see\n"))


class FindingsTest(LeakHomeTest):
    def test_every_offending_line_is_listed(self):
        refusal = self.assert_refused(self.check(f"{TILDE}/a/b\nfine\nowner/nope and {TILDE}/c/d\n"))

        self.assertIn(f"notes.md:1: outside path {TILDE}/a/b", refusal)
        self.assertIn("notes.md:3: private repo owner/nope", refusal)
        self.assertIn(f"notes.md:3: outside path {TILDE}/c/d", refusal)
        self.assertIn("fix: fix each line as it says, then commit", refusal)

    def test_a_private_project_passes_files_every_rule_refuses_and_says_it_checked_nothing(self):
        result = self.check(
            f"part of owner/home, see {TILDE}/dev/elsewhere and owner/secret\n", project="site"
        )

        self.assert_passes(result)
        self.assertEqual(
            result.stdout,
            f"leak check skipped in site at {self.site}: the project is private, so it has"
            " nothing to check\n",
        )


if __name__ == "__main__":
    unittest.main()
