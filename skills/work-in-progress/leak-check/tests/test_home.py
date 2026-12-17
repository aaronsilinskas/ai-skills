"""How the scripts find the home: ``LEAK_CHECK_HOME``, or ``leak-check.toml`` upward from the
current folder, and never kaizen's ``kaizen.toml`` or ``KAIZEN_HOME``."""

import unittest

from leak_home import HOME_FILE, TILDE, LeakHomeTest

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
        (other / "leak-check.toml").write_text(HOME_FILE)
        (other / ".git").write_text(f"gitdir: {self.tmp}/elsewhere/.git/worktrees/nested\n")

        refusal = self.assert_refused(self.checkout(cwd=other))

        self.assertIn(f"LEAK_CHECK_HOME names {self.home}", refusal)

    def test_the_variable_written_from_tilde_finds_the_home(self):
        refusal = self.assert_refused(self.checkout(LEAK_CHECK_HOME=f"{TILDE}/dev/home"))

        self.assertIn("notes.md:1: private repo owner/secret", refusal)

    def test_the_variable_and_the_home_file_disagreeing_is_refused_naming_only_the_variables_root(
        self,
    ):
        other = self.tmp / "second" / "deep"
        (other / "projects").mkdir(parents=True)
        (other / "leak-check.toml").write_text(HOME_FILE)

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
        (bare / "leak-check.toml").write_text(HOME_FILE)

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
        (self.worktree / "leak-check.toml").write_text(HOME_FILE)

    def commit_notes(self, text: str) -> None:
        (self.worktree / "notes.md").write_text(text)
        self.git(self.worktree, "add", "notes.md")

    def test_the_worktrees_home_file_is_read_and_a_warning_names_both_roots(self):
        (self.worktree / "leak-check.toml").write_text('[leak]\nown = ["only-in-worktree"]\n')
        self.commit_notes("only-in-worktree\n")

        result = self.run_script("checkout", cwd=self.worktree)

        refusal = self.assert_refused(result)
        self.assertIn("notes.md:1: own reference only-in-worktree", refusal)
        self.assertIn(
            f"warning: home: using the worktree {self.worktree}; LEAK_CHECK_HOME names {self.home}",
            refusal,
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
