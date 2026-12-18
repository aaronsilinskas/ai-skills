"""The leak check's rules, run through the ``checkout`` script on a fixture public project."""

import unittest

from leak_home import TILDE, LeakHomeTest

DOLLAR = "$"
SLASH_HOME = "/" + "home"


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

    def test_a_path_outside_the_project_is_refused_whether_or_not_the_home_registers_it(self):
        cases = {
            "the home root": "{tilde}/dev/home/docs/index.md",
            "another project": "{tilde}/work/site/README.md",
            "another project, absolute": "{user}/work/site",
            "a worktree folder outside every project": "{tilde}/trees/proto/fix-3-thing",
            "a sibling of the project": "{tilde}/dev/proto-old/x",
            "out of the project through ..": "{tilde}/dev/proto/../home/x",
            "under the user's home directory": "{user}/private/plans.md",
            "real folders before a <...> folder": "{tilde}/dev/real/<name>",
            "real folders before a variable folder": "{tilde}/dev/real/{dollar}NAME",
            "the user's home directory before a <...> folder": "{user}/<dir>/notes",
            "a named folder after a <...> folder": "{tilde}/dev/<x>/priv",
            "a named folder after a variable folder": "{dollar}HOME/{dollar}X/priv",
            "out of a variable folder through ..": "{tilde}/dev/{dollar}X/../priv",
            "a variable folder whose default names a folder": "{dollar}HOME/dev/{dollar}{{P:-priv}}",
            "a variable folder that strips a named prefix": '{dollar}HOME/{dollar}{{1#"priv"}}',
        }
        for case, path in cases.items():
            with self.subTest(case):
                path = path.format(user=self.user, tilde=TILDE, dollar=DOLLAR)

                refusal = self.assert_refused(self.check(f"see {path}\n"))

                self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_placeholder_path_is_not_a_path(self):
        cases = {
            "<...> folders": "{tilde}/<dir>/<name>",
            "a <...> folder under one word": "{tilde}/dev/<project>",
            "a variable folder under one word": "{tilde}/dev/{dollar}PROJECT",
            "a variable folder that strips no named prefix": '{dollar}HOME/{dollar}{{1#"{tilde}/"}}',
            "one word": "{tilde}/dev",
            "one word or none before an ellipsis": "{tilde}/dev/... and {tilde}/... and ~/ hold it",
            "nothing before an ellipsis": "see ~/\u2026 for the path",
        }
        for case, text in cases.items():
            with self.subTest(case):
                self.assert_passes(self.check(text.format(tilde=TILDE, dollar=DOLLAR) + "\n"))

    def test_an_allowed_path_covers_only_what_is_under_it(self):
        self.write_home_file(f'[leak]\nown = ["owner/home"]\nallow = ["{TILDE}/.tool"]\n')

        refusal = self.assert_refused(self.check(f"{TILDE}/.toolbox/x\n"))

        self.assertIn(f"outside path {TILDE}/.toolbox/x", refusal)

    def test_an_outside_path_naming_a_home_owner_is_reported_once_as_a_path(self):
        refusal = self.assert_refused(self.check(f"see {TILDE}/src/owner/secret\n"))

        self.assertIn(f"outside path {TILDE}/src/owner/secret", refusal)
        self.assertNotIn("private repo", refusal)


class HomeSpellingTest(LeakHomeTest):
    """Every way to write a home directory is a path. The spellings are joined at run time, like
    ``TILDE``, so this file holds none."""

    def assert_outside_path(self, path: str, before: str = "see ") -> None:
        refusal = self.assert_refused(self.check(f"{before}{path}\n"))

        self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_a_tilde_path_after_a_shell_operator_is_refused(self):
        cases = {
            "redirect": ("2>{tilde}/dev/secret/log", "{tilde}/dev/secret/log"),
            "after ;": ("make;{tilde}/dev/secret/run", "{tilde}/dev/secret/run"),
            "pipe": ("cat x|{tilde}/dev/secret/bin", "{tilde}/dev/secret/bin"),
            "after !": ("!{tilde}/dev/secret/x", "{tilde}/dev/secret/x"),
        }
        for case, (text, path) in cases.items():
            with self.subTest(case):
                text, path = (t.format(tilde=TILDE) for t in (text, path))

                refusal = self.assert_refused(self.check(text + "\n"))

                self.assertIn(f"notes.md:1: outside path {path} (fix:", refusal)

    def test_the_home_variable_is_the_users_home_directory(self):
        for variable in (DOLLAR + "HOME", DOLLAR + "{HOME}"):
            with self.subTest(variable):
                self.assert_outside_path(f"{variable}/dev/secret/x")
                self.assert_passes(self.check(f"see {variable}/dev/proto/x\n"))

    def test_another_users_home_directory_is_refused(self):
        cases = {
            "under /home": ("see ", f"{SLASH_HOME}/other/dev/x"),
            "under /home, in a file URL": ("file://", f"{SLASH_HOME}/other/x"),
            "tilde and a user name": ("see ", f"{TILDE}other/dev/x"),
            "tilde and a user name in a file URL": ("file://", f"{TILDE}other/dev/x"),
            "tilde and a user name before a <...> folder": ("see ", f"{TILDE}other/<x>"),
            "out of a container user's home through ..": (
                "see ",
                f"{SLASH_HOME}/node/../other/dev/priv",
            ),
        }
        for case, (before, path) in cases.items():
            with self.subTest(case):
                self.assert_outside_path(path, before)

    def test_another_users_home_directory_with_no_folder_is_refused(self):
        refusal = self.assert_refused(self.check(f"cd {TILDE}other/ now\n"))

        self.assertIn(f"notes.md:1: outside path {TILDE}other (fix:", refusal)

    def test_the_users_home_directory_is_refused_when_it_is_a_container_users(self):
        container_home = f"{SLASH_HOME}/vscode"
        self.repo(self.proto, f"see {container_home}/dev/priv\n")

        refusal = self.assert_refused(self.run_script("checkout", env=self.env(HOME=container_home)))

        self.assertIn(f"notes.md:1: outside path {container_home}/dev/priv (fix:", refusal)

    def test_the_users_home_directory_in_another_case_is_refused(self):
        self.assert_outside_path(f"{str(self.user).lower()}/private/x")

    def test_tilde_and_the_users_own_name_is_the_users_home_directory(self):
        self.assert_passes(self.check(f"see {TILDE}someone/dev/proto/x\n"))


class RegressionGuardTest(LeakHomeTest):
    """Every leak a review of the leak check found, from #394 on: each stays refused."""

    def test_every_leak_a_review_found_stays_refused(self):
        user, latin_1 = str(self.user), "latin-1"
        cases = {
            "tilde after >": f"2>{TILDE}/dev/priv/log",
            "tilde after ;": f"make;{TILDE}/dev/priv/run",
            "tilde after |": f"cat x|{TILDE}/dev/priv/bin",
            "tilde after !": f"!{TILDE}/dev/priv/x",
            "the home variable": f"see {DOLLAR}HOME/dev/priv",
            "the home variable in braces": f"see {DOLLAR}{{HOME}}/dev/priv",
            "tilde and a user name": f"see {TILDE}other/dev/priv",
            "another user under /home": f"see {SLASH_HOME}/other/dev/priv",
            "the user's home directory in another case": f"see {user.lower()}/dev/priv",
            "an own pattern in another case": "part of OWNER/HOME",
            "a named folder after a <...> folder": f"see {TILDE}/dev/<x>/priv",
            "a named folder after a variable folder": f"see {DOLLAR}HOME/{DOLLAR}X/priv",
            "out of a variable folder through ..": f"see {TILDE}/dev/{DOLLAR}X/../priv",
            "a variable folder's default": f"see {DOLLAR}HOME/dev/{DOLLAR}{{P:-priv}}",
            "a variable folder's stripped prefix": f'see {DOLLAR}HOME/{DOLLAR}{{1#"priv"}}',
            "a Latin-1 folder": f"see {TILDE}/caf\xe9/priv/x",
            "a Latin-1 user under /home": f"see {SLASH_HOME}/j\xf6rg/dev/priv",
            "a Latin-1 folder under the home variable": f"see {DOLLAR}HOME/r\xe9sum.../priv",
            "a control byte in a folder": f"see {TILDE}/de\x01v/priv",
            "out of a container user's home": f"see {SLASH_HOME}/node/../other/dev/priv",
            "tilde and a user name with no folder": f"cd {TILDE}other/ now",
            "tilde and a user name before a <...> folder": f"see {TILDE}other/<x>",
            "a binary file": f"a\0b\nsee {TILDE}/dev/priv/x",
            "an ANSI escape inside a tilde path": f"see {TILDE}/dev\x1b[0m/priv",
            "an ANSI escape inside a home variable path": f"see {DOLLAR}HOME/dev\x1b[0m/priv",
            "a character set escape inside a tilde path": f"see {TILDE}/dev\x1b(B/priv",
            "an ANSI escape after a <...> folder": f"see {TILDE}/<dir>\x1b[0m/priv",
        }
        container_home = f"{SLASH_HOME}/vscode"
        own_home_cases = {
            "the user's home when it is a container user's": (
                f"see {container_home}/dev/priv",
                container_home,
            ),
            "the user's home when it is a container user's, in another case": (
                f"see {container_home}/dev/x",
                f"{SLASH_HOME}/VSCode",
            ),
        }
        for case, (text, user_home) in {
            **{case: (text, str(self.user)) for case, text in cases.items()},
            **own_home_cases,
        }.items():
            with self.subTest(case):
                self.repo(self.proto)
                (self.proto / "notes.md").write_bytes(f"{text}\n".encode(latin_1))
                self.git(self.proto, "add", "notes.md")

                self.assert_refused(self.run_script("checkout", env=self.env(HOME=user_home)))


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

    def test_an_own_reference_in_another_case_is_refused(self):
        self.write_home_file('[leak]\nown = ["owner/home", "Codename"]\n')

        refusal = self.assert_refused(self.check("the CODENAME build\n"))

        self.assertIn("notes.md:1: own reference Codename", refusal)


class PassingTextTest(LeakHomeTest):
    def test_text_naming_only_the_project_public_repos_and_third_parties_passes(self):
        cases = {
            "the project's path": "{tilde}/dev/proto/src/main.py",
            "the project's path, absolute": "{user}/dev/proto",
            "a worktree inside the project": "{tilde}/dev/proto/.claude/worktrees/fix-3/x",
            "a registered public project's repo": (
                "owner/proto#4 and https://github.com/owner/proto.git"
            ),
            "third-party owners": "third/party and https://github.com/astral-sh/uv",
            "a registered public project's repo in another case": "Owner/Proto#4",
            "a public repo before a full stop": "ends with owner/proto.",
            "tilde in a regex": "s.replace(/~~/g, '').replace(/~(.*?)~/g, '$1')",
        }
        for case, text in cases.items():
            with self.subTest(case):
                text = text.format(user=self.user, tilde=TILDE)

                result = self.check(text + "\n")

                self.assert_passes(result)
                self.assertIn("leak check found nothing in proto at", result.stdout)

    def test_prose_and_code_like_a_home_spelling_pass(self):
        cases = {
            "redirects and pipes": "cmd 2>/dev/null; echo ok | less && ! true",
            "a relative path with a home folder": "src/home/views/index.py",
            "a URL with a home folder": "https://example.com/home/docs/start",
            "a variable that starts like the home one": "{dollar}HOMEBREW_PREFIX/bin",
            "the home variable alone": "{dollar}HOME and {dollar}{{HOME}}",
            "the home variable and one word": "{dollar}HOME/dev",
            "the home variable before a <...> folder": "{dollar}HOME/<dir>",
            "a <...> user under /home": "{slash_home}/<user>/x",
            "a version range": "pkg@~1.2/latest",
            "a match operator": "$x !~ /re/ and $y =~/re/",
            "strikethrough": "~~old~~/new",
        }
        for case, text in cases.items():
            with self.subTest(case):
                text = text.format(dollar=DOLLAR, slash_home=SLASH_HOME, tilde=TILDE)

                self.assert_passes(self.check(text + "\n"))

    def test_a_user_folder_in_a_url_passes(self):
        self.assert_passes(self.check(f"see https://cs.example.edu/{TILDE}bob/papers\n"))

    def test_a_bitwise_not_before_a_division_passes(self):
        self.assert_passes(self.check(f"x = {TILDE}mask/2\n"))

    def test_a_container_users_home_directory_passes(self):
        cases = {
            "a Node image": f"WORKDIR {SLASH_HOME}/node/app",
            "a CI runner": f"cd {SLASH_HOME}/runner/work/proto",
            "a dev container": f"cd {SLASH_HOME}/vscode/src",
        }
        for case, text in cases.items():
            with self.subTest(case):
                self.assert_passes(self.check(text + "\n"))

    def test_paths_and_repos_the_home_allows_pass(self):
        allow = f'"{TILDE}/.tool", "{self.user}/Library/Tool", "Owner/Archived"'
        self.write_home_file(f'[leak]\nown = ["owner/home"]\nallow = [{allow}]\n')
        text = (
            f"{TILDE}/.tool/settings.json, {self.user}/Library/Tool/x and github.com/owner/archived"
            " and OWNER/ARCHIVED\n"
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

    def test_a_refusal_of_findings_ends_with_the_fix_for_committed_text(self):
        refusal = self.assert_refused(self.check(f"{TILDE}/a/b\n"))

        self.assertTrue(refusal.endswith("  fix: fix each line as it says, then commit\n"), refusal)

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
