"""How the scripts find the home: ``LEAK_CHECK_HOME``, or ``leak-check.toml`` upward from the
current folder, and never kaizen's ``kaizen.toml`` or ``KAIZEN_HOME``."""

import unittest

from leak_home import HOME_FILE_TEXT, TILDE, LeakHomeTest

INSTALL_FIX = "fix: run the leak-check skill's install step in the home"


class FindHomeTest(LeakHomeTest):
    def setUp(self) -> None:
        super().setUp()
        self.repo(self.proto, "see owner/secret\n")

    def checkout(self, cwd=None, **env: str):
        """The ``checkout`` script run on ``proto`` from *cwd* with *env* changes."""
        return self.run_script("checkout", str(self.proto), cwd=cwd or self.tmp, env=self.env(**env))

    def test_the_home_file_is_found_upward_from_a_subdirectory(self):
        deep = self.home / "src" / "deep"
        deep.mkdir(parents=True)

        refusal = self.assert_refused(self.checkout(cwd=deep, LEAK_CHECK_HOME=""))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_the_variable_and_the_home_file_agreeing_is_the_home_without_a_warning(self):
        result = self.checkout(cwd=self.home)

        self.assertIn("notes.md:1: private repo owner/secret", self.assert_refused(result))
        self.assertNotIn("warning", result.stderr)

    def test_a_git_worktree_of_another_repo_inside_the_homes_tree_is_still_refused(self):
        other = self.home / "nested"
        (other / "projects").mkdir(parents=True)
        (other / "leak-check.toml").write_text(HOME_FILE_TEXT)
        (other / ".git").write_text(f"gitdir: {self.tmp}/elsewhere/.git/worktrees/nested\n")

        refusal = self.assert_refused(self.checkout(cwd=other))

        self.assertIn(f"LEAK_CHECK_HOME names {self.home}", refusal)

    def test_the_variable_written_from_tilde_finds_the_home(self):
        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=f"{TILDE}/dev/home"))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_the_variable_written_from_tilde_and_the_users_name_finds_the_home(self):
        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=f"{TILDE}someone/dev/home"))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_the_variable_naming_an_unknown_users_home_is_refused_naming_it(self):
        value = f"{TILDE}nosuchuser-leak-check/dev/home"

        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=value))

        self.assertIn(f"LEAK_CHECK_HOME is {value}", refusal)

    def test_the_variable_alone_from_outside_the_homes_tree_does_not_warn(self):
        result = self.checkout(cwd=self.tmp)

        self.assertIn("notes.md:1: private repo owner/secret", self.assert_refused(result))
        self.assertNotIn("warning", result.stderr)

    def test_kaizen_home_holding_the_home_file_while_the_variable_is_unset_asks_for_a_restart(
        self,
    ):
        env = {"LEAK_CHECK_HOME": "", "KAIZEN_HOME": str(self.home)}
        (self.home / "kaizen.toml").write_text(HOME_FILE_TEXT)

        refusal = self.assert_refused(self.checkout(**env))

        self.assertIn(f"{self.home} holds leak-check.toml", refusal)
        self.assertIn("fix: set LEAK_CHECK_HOME", refusal)
        self.assertIn("restart the session", refusal)
        self.assertNotIn("only kaizen", refusal)

    def test_a_commented_home_file_with_an_empty_allow_list_is_read(self):
        self.write_home_file('# the leak check\n[leak]\nown = ["owner/home"]  # own\nallow = []\n')

        refusal = self.assert_refused(self.checkout())

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_the_variable_and_the_home_file_disagreeing_is_refused_naming_only_the_variables_root(
        self,
    ):
        other = self.tmp / "second" / "deep"
        (other / "projects").mkdir(parents=True)
        (other / "leak-check.toml").write_text(HOME_FILE_TEXT)

        refusal = self.assert_refused(self.checkout(cwd=other))

        self.assertIn(f"LEAK_CHECK_HOME names {self.home}", refusal)
        self.assertIn(f"fix: run it from inside {self.home}", refusal)
        self.assertNotIn("second", refusal)

    def test_neither_finding_a_home_is_refused_with_a_fix_naming_both(self):
        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=""))

        self.assertIn("no home found", refusal)
        self.assertRegex(refusal, r"fix:.*LEAK_CHECK_HOME.*leak-check\.toml")

    def test_the_variable_naming_a_folder_without_the_home_file_is_refused(self):
        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=str(self.tmp / "nowhere")))

        self.assertRegex(refusal, r"LEAK_CHECK_HOME(.|\n)*leak-check\.toml")

    def test_a_home_without_a_projects_folder_is_refused_naming_it(self):
        bare = self.tmp / "bare"
        bare.mkdir()
        (bare / "leak-check.toml").write_text(HOME_FILE_TEXT)

        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=str(bare)))

        self.assertRegex(refusal, r"registry folder(.|\n)*projects(.|\n)*fix:")

    def test_a_malformed_home_file_is_refused_naming_it(self):
        cases = {
            "bad toml": ("leak = \n", "is not valid TOML"),
            "no leak patterns": ("", "missing 'leak.own'"),
            "leak not a table": ("leak = 1\n", "'leak' must be a table"),
            "leak.own not a list": ('[leak]\nown = "x"\n', "'leak.own' must be a list"),
            "empty leak pattern": ('[leak]\nown = [""]\n', "'leak.own' must be a list"),
            "leak.allow not a list": ('[leak]\nown = []\nallow = "x"\n', "'leak.allow'"),
            "allowed entry neither a path nor a repo": (
                '[leak]\nown = []\nallow = ["x"]\n',
                "'leak.allow'",
            ),
            "allowed path holds the home": ('[leak]\nown = []\nallow = ["/"]\n', "holds the home"),
        }
        for case, (text, reason) in cases.items():
            with self.subTest(case):
                self.write_home_file(text)

                refusal = self.assert_refused(self.checkout())

                self.assertRegex(refusal, rf"leak-check\.toml(.|\n)*{reason}")


class RegistryPageTest(LeakHomeTest):
    def test_a_malformed_registry_page_is_refused_naming_the_page_and_the_problem(self):
        good = "path: /x\ngithub: owner/x\npublic: true\n"
        cases = {
            "no frontmatter": ("path: /x\n", "no registry frontmatter"),
            "unclosed frontmatter": (f"---\n{good}", "no registry frontmatter"),
            "a line without a colon": (f"---\n{good}oops\n---\n", "frontmatter line 'oops' is not 'key: value'"),
            "a missing field": ("---\npath: /x\npublic: true\n---\n", "missing field 'github'"),
            "an empty field": ("---\npath: /x\ngithub:\npublic: true\n---\n", "field 'github' is ''"),
            "github not owner/repo": (
                "---\npath: /x\ngithub: nope\npublic: true\n---\n",
                "field 'github' is 'nope', not owner/repo",
            ),
            "public not a bool": (
                "---\npath: /x\ngithub: owner/x\npublic: yes\n---\n",
                "field 'public' is 'yes', not true or false",
            ),
            "a relative path": (
                "---\npath: dev/x\ngithub: owner/x\npublic: true\n---\n",
                "field 'path' is 'dev/x', not an absolute path",
            ),
        }
        self.repo(self.proto, "clean\n")
        page = self.home / "projects" / "bad.md"
        for case, (text, problem) in cases.items():
            with self.subTest(case):
                page.write_text(text)

                refusal = self.assert_refused(self.run_script("checkout"))

                self.assertIn(f"refused: {page}: {problem}", refusal)

    def test_a_page_with_comments_quotes_and_unknown_keys_is_read(self):
        page = "---\n# the project\npath: '{proto}'\ngithub: \"owner/proto\"\npublic: true\n"
        page += "check: make test\n---\nNotes.\n"
        (self.home / "projects" / "proto.md").write_text(page.format(proto=self.proto))
        (self.home / "projects" / "README.md").write_text("Not a page.\n")

        self.assert_passes(self.run_script("checkout", cwd=self.repo(self.proto, "clean\n")))


class KaizenOnlyHomeTest(LeakHomeTest):
    """A home set up only for kaizen: the scripts read none of its names, and refuse with the
    install step as the fix."""

    def setUp(self) -> None:
        super().setUp()
        (self.home / "leak-check.toml").rename(self.home / "kaizen.toml")
        self.repo(self.proto, "see owner/secret\n")

    def test_a_home_with_only_kaizen_toml_found_upward_is_refused_naming_the_install_step(self):
        refusal = self.assert_refused(
            self.run_script(
                "checkout", str(self.proto), cwd=self.home, env=self.env(LEAK_CHECK_HOME="")
            )
        )

        self.assertIn("no leak-check.toml found", refusal)
        self.assertIn(INSTALL_FIX, refusal)

    def test_kaizen_home_alone_is_not_read_and_is_refused_naming_the_install_step(self):
        env = self.env(LEAK_CHECK_HOME="", KAIZEN_HOME=str(self.home))

        refusal = self.assert_refused(self.run_script("checkout", env=env))

        self.assertIn("no leak-check.toml found", refusal)
        self.assertIn(INSTALL_FIX, refusal)
        self.assertNotIn("private repo", refusal)

    def test_the_variable_naming_a_home_with_only_kaizen_toml_is_refused_naming_the_install_step(
        self,
    ):
        refusal = self.assert_refused(self.run_script("checkout"))

        self.assertIn("which has only kaizen.toml", refusal)
        self.assertIn(INSTALL_FIX, refusal)


class HomeWorktreeTest(LeakHomeTest):
    """A linked git worktree of the home is the home inside it."""

    def setUp(self) -> None:
        super().setUp()
        # The home registers itself, public, and its facts stay untracked, so the check finds
        # only what a test commits.
        for page in ("proto.md", "site.md"):
            (self.home / "projects" / page).unlink()
        page = f"---\npath: {self.home}\ngithub: owner/home\npublic: true\n---\n"
        (self.home / "projects" / "home.md").write_text(page)
        self.repo(self.home, "leak-check.toml\nprojects/\n", name=".gitignore")
        self.git(self.home, "commit", "-q", "-m", "Make a home")
        self.worktree = self.home / ".claude" / "worktrees" / "fix-7-x"
        self.git(self.home, "worktree", "add", "-q", "-b", "fix-7-x", str(self.worktree))
        (self.worktree / "projects").mkdir()
        (self.worktree / "projects" / "home.md").write_text(page)
        (self.worktree / "leak-check.toml").write_text(HOME_FILE_TEXT)

    def commit_notes(self, text: str) -> None:
        (self.worktree / "notes.md").write_text(text)
        self.git(self.worktree, "add", "notes.md")

    def test_the_worktrees_home_file_is_read(self):
        (self.worktree / "leak-check.toml").write_text('[leak]\nown = ["only-in-worktree"]\n')
        self.commit_notes("only-in-worktree\n")

        refusal = self.assert_refused(self.run_script("checkout", cwd=self.worktree))

        self.assertIn("notes.md:1: own reference only-in-worktree", refusal)

    def test_running_in_the_homes_worktree_warns_naming_both_roots(self):
        result = self.run_script("checkout", cwd=self.worktree)

        self.assert_passes(result)
        self.assertEqual(
            result.stderr,
            f"warning: home: using the worktree {self.worktree}; LEAK_CHECK_HOME names {self.home}\n",
        )

    def test_the_check_in_a_worktree_allows_the_main_checkouts_paths(self):
        self.commit_notes(f"see {TILDE}/dev/home/wiki/index.md and {self.home}/AGENTS.md\n")

        self.assert_passes(self.run_script("checkout", cwd=self.worktree))

    def test_running_in_the_homes_main_checkout_does_not_warn(self):
        result = self.run_script("checkout", cwd=self.home)

        self.assert_passes(result)
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
