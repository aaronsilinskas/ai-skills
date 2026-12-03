"""``kaizen spec start``: create a spec's integration branch on origin."""

import argparse
import json

from kaizen.shared.branch import integration_branch, origin_has_branch, remote_default_branch
from kaizen.shared.command_records import HomeCommand
from kaizen.shared.common import RefusalError, Runner, Say, Subparsers, run_or_refuse
from kaizen.shared.home import Home
from kaizen.shared.leak import SKIPPED_PRIVATE, leak_check
from kaizen.shared.registry import resolve_current

SPEC_LABEL = "spec"


def start(
    spec: int,
    run: Runner,
    *,
    home: Home,
    dry_run: bool = False,
    say: Say = print,
) -> str:
    """Push spec *spec*'s integration branch to ``origin`` from its default branch; returns its
    name."""
    project = resolve_current(run, home.registry)
    checkout = project.main_checkout
    say(f"{project.name} project at {checkout}")
    title = _open_spec_title(project.github, spec, run)
    say(f"spec #{spec} is open: {title}")
    branch = integration_branch(spec)
    next_step = f"`kaizen ticket start {project.name} <issue> --spec {spec}`"
    if origin_has_branch(checkout, branch, run):
        raise RefusalError(
            f"origin already has {branch}: spec #{spec} is started",
            f"continue it: start each ticket's worktree with {next_step}",
        )
    say(f"origin has no {branch} yet")
    default = remote_default_branch(checkout, run)
    base = f"origin/{default}"

    if dry_run:
        say(f"would fetch origin in {checkout}")
        say(f"would run the leak check on {base}")
        say(f"would push {branch} to origin from {base}")
        return branch

    # Fetching moves only remote-tracking refs, so a leak refusal after it still changes nothing.
    run(["git", "-C", checkout, "fetch", "origin"])
    say(f"fetched origin in {checkout} (default branch {default})")
    # The branch's commit is origin's, not the main checkout's, which may hold other work.
    checked = leak_check(project.path, home, run, base, public=project.public)
    say(f"leak check found nothing in {base}" if checked else SKIPPED_PRIVATE)
    # Pushing the remote-tracking ref makes no local branch, so the main checkout is untouched.
    run(["git", "-C", checkout, "push", "origin", f"refs/remotes/{base}:refs/heads/{branch}"])
    say(f"pushed {branch} to origin from {base}")
    say(f"start ticket worktrees with {next_step}")
    return branch


def add_parser(subparsers: Subparsers) -> None:
    parser = subparsers.add_parser(
        "start",
        help="create a spec's integration branch on origin",
        description=(
            "Run from the project's root. Check that the issue is an open spec and that origin "
            "has no spec-<N> yet, run the leak check, then push spec-<N> to origin from origin's "
            "default branch; no local branch is made, and the main checkout's working tree and "
            "current branch are unchanged. A spec already on origin is refused: continue it "
            "with `kaizen ticket start <project> <issue> --spec <N>`."
        ),
    )
    parser.add_argument("spec", type=int, help="the spec's issue number")
    parser.add_argument("--dry-run", action="store_true", help="run only queries; print the plan")
    parser.set_defaults(command=HomeCommand(_command))


def _command(args: argparse.Namespace, run: Runner, home: Home) -> None:
    start(args.spec, run, home=home, dry_run=args.dry_run)


def _open_spec_title(github: str, spec: int, run: Runner) -> str:
    """The title of issue *spec*; refuses unless it is open and labelled ``spec``."""
    out = run_or_refuse(
        ["gh", "-R", github, "issue", "view", str(spec), "--json", "state,title,labels"],
        run,
        f"could not read issue #{spec} in {github}",
        f"check the spec number and that `gh -R {github} issue view {spec}` works",
    )
    data = json.loads(out)
    title = str(data["title"])
    if data["state"] != "OPEN":
        raise RefusalError(
            f"issue #{spec} is closed: {title}",
            "pass the number of an open spec, or reopen this one if its work is still wanted",
        )
    if SPEC_LABEL not in {label["name"] for label in data["labels"]}:
        raise RefusalError(
            f"issue #{spec} is not labelled {SPEC_LABEL}: {title}",
            "pass the spec's issue number, not a ticket's or an idea's",
        )
    return title
