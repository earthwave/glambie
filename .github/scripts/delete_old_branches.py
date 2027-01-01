"""
Delete branches where the HEAD commit is older than x days, 30 by default.

This is mainly to keep the repository tidy, but also serves as a subtle incentive to complete Pull Requests.

Currently this script is written to use purely Python builtins and shell commands.
A bespoke CI container might improve this in future.
"""

import argparse
import shutil
import subprocess
from datetime import UTC, datetime


def _run_git(git_executable: str, *arguments: str) -> str:
    """Run a git command without invoking a shell.

    Parameters
    ----------
    git_executable : str
        Path to the git executable.
    *arguments : str
        Arguments to pass to git.

    Returns
    -------
    str
        The output from the git command.
    """
    # The executable is resolved from PATH and all arguments are passed as separate argv items.
    return subprocess.check_output(  # noqa: S603
        [git_executable, *arguments],
        text=True,
    )


def main(branch_age_limit_days: int, dry_run: bool) -> None:
    """
    Delete branches where the HEAD commit is older than a certain number of days.

    Parameters
    ----------
    branch_age_limit_days : int
        Will delete all branches where the HEAD commit is older than this number of days.
    dry_run : bool
        If true, will complete all the steps up to but not including the actual deletion of a branch, then stop.

    Raises
    ------
    FileNotFoundError
        If the git executable is not available.
    """
    log_prefix = "While tidying branches: "
    git_executable = shutil.which("git")
    if git_executable is None:
        raise FileNotFoundError("Could not find the git executable.")

    # fetch a list of all branches
    _run_git(git_executable, "fetch", "--prune")
    all_branch_refs = _run_git(git_executable, "branch", "-r").splitlines()

    # Extract full branch names so branches with slashes are preserved.
    branch_names = [
        branch_ref.strip().removeprefix("origin/")
        for branch_ref in all_branch_refs
        if branch_ref.strip().startswith("origin/") and " -> " not in branch_ref
    ]

    # Do not consider the protected branches.
    branch_names = [branch for branch in branch_names if branch not in {"main", "master"}]

    # for each branch, get the time since the last commit
    # There are 86,400 seconds per day.
    deleted_something = False
    for branch_name in branch_names:
        posix_date_of_youngest_commit = int(
            _run_git(git_executable, "log", "-n", "1", "--format=%ct", f"origin/{branch_name}").strip()
        )
        days_since_last_commit = int((datetime.now(UTC).timestamp() - posix_date_of_youngest_commit) // 86400)
        age_description = "older" if days_since_last_commit > branch_age_limit_days else "younger"
        print(
            log_prefix + f"The last commit on remote branch {branch_name} was made {days_since_last_commit} "
            f"days ago, which is {age_description} than the limit of {branch_age_limit_days} days."
        )

        if days_since_last_commit > branch_age_limit_days:
            # The branch is too old and will be deleted
            log_message = (
                log_prefix + f"Deleted branch {branch_name} because the last commit was "
                f"{days_since_last_commit} days old, which is older than the limit of "
                f"{branch_age_limit_days} days."
            )
            if dry_run:
                print("DRY RUN, NO ACTION TAKEN: " + log_message)
            else:
                _run_git(git_executable, "push", "origin", "--delete", branch_name)
                print(log_message)
                deleted_something = True

    if not deleted_something:
        print(log_prefix + "Did not delete any branches.")


if __name__ == "__main__":  # pragma: no cover
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--branch_age_limit_days",
        type=int,
        default=30,
        help="The script will delete branches whose most recent commit is older than this.",
    )

    parser.add_argument(
        "--dry_run",
        action="store_true",
        help="If true, prints which branches the script plans to delete but do not actually delete them.",
    )

    parsed_args = parser.parse_args()
    main(
        branch_age_limit_days=parsed_args.branch_age_limit_days,
        dry_run=parsed_args.dry_run,
    )
