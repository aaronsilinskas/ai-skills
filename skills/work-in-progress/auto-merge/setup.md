# Auto-merge: setup mode

Show each draft and write each part only after the user confirms it.

1. **Scan.** List the project's tracked files with `git -C <path> ls-files`, and show them sorted into the levels, by top-level folder and root file.
2. **`code_paths`**, only when the page lacks it.
   Draft it from the checkout's top-level tracked folders and root files: keep every one that holds code or builds, configures or ships the project, and leave out the ones that hold only docs, notes and images.
   Show the page's diff, and on confirmation add the line before the frontmatter's closing `---`.
   When the user declines, write nothing: every PR in the project stays at **everything else**.
3. **Levels.** Ask which levels may auto-merge in this project, recommending **docs only**; `none` records a project that may auto-merge nothing.
   Show the line's diff, and on confirmation set this project's entry, keeping every other project's.
   A new line goes just before the `## Home` heading, or at the end of `AGENTS.md`.
   When `AGENTS.md` holds more than one auto-merge line, or one you can't read, ask the user to fix it by hand first.
4. **Report** each file written and each part declined; the home's changes go in through the home's own commit flow.
