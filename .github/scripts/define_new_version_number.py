"""
Works out what the next version number should be and writes it to a file.

The deployment workflow reads this file and updates the project version before building and tagging the release.

Currently this script is written to use purely Python builtins and shell commands.
A bespoke CI container might improve this in future.
"""

import argparse
import re
import shutil
import subprocess
from pathlib import Path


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


def main(version_txt_filename: str | Path, major_minor_version_txt_filename: str | Path) -> None:
    """
    Work out the next version number and write it to version_txt_filename.

    Parameters
    ----------
    version_txt_filename : str | Path
        The filename that will contain the full version number once the script is complete in the format "v1.2.3" etc.
    major_minor_version_txt_filename : str | Path
        The filename that should contain the major and minor version numbers before the script is called,
        in the format "v1.2" etc.

    Raises
    ------
    FileNotFoundError
        If the git executable is not available.
    ValueError
        If the major/minor version or a matching version tag is invalid.
    """
    git_executable = shutil.which("git")
    if git_executable is None:
        raise FileNotFoundError("Could not find the git executable.")

    # Grab all repository version tags.
    log_prefix = "while defining new version number: "
    version_tags = [tag for tag in _run_git(git_executable, "tag", "--sort=authordate").splitlines() if "v" in tag]
    if not version_tags:
        print(log_prefix + "Did not detect any tags previously existing in this repository.")

    # load the current major/minor version number
    major_minor_version = Path(major_minor_version_txt_filename).read_text().splitlines()[0]
    if not major_minor_version.startswith("v"):
        raise ValueError(f"Expected a major/minor version starting with 'v', got {major_minor_version!r}.")
    print(
        log_prefix + f"Major/minor version number read from file {major_minor_version_txt_filename} "
        f"as {major_minor_version}"
    )

    # find the latest tag matching major_minor_version.txt and use it to set the build number
    # note we iterate through version_tags in reverse time order
    found_previous_build_of_this_major_minor_version = False
    for tag in reversed(version_tags):
        if major_minor_version in tag and not found_previous_build_of_this_major_minor_version:
            print(log_prefix + f"Found tag {tag} which appears to indicate last matching build.")
            found_previous_build_of_this_major_minor_version = True
            build_numbers = re.findall(r"\d+", tag)
            if not build_numbers:
                raise ValueError(f"Version tag {tag!r} contains no numeric version.")
            current_build_number = build_numbers[-1]
            new_version_number = tag[: tag.rfind(current_build_number)] + str(int(current_build_number) + 1)

    # if there is no previous build, we want to publish build number 0
    if not found_previous_build_of_this_major_minor_version:
        new_version_number = major_minor_version + ".0"
        print(
            log_prefix + f"Did not find any tags matching major/minor version {major_minor_version}, "
            f"so publishing {new_version_number}."
        )

    # save the version number to file for use in the rest of the CD chain
    Path(version_txt_filename).write_text(new_version_number)
    print(log_prefix + f"Wrote new version number {new_version_number} to {version_txt_filename}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--version_txt_filename",
        type=str,
        default="full_version.txt",
        help="This script will create a file with this name containing the next version number.",
    )

    parser.add_argument(
        "--major_minor_version_txt_filename",
        type=str,
        default="major_minor_version.txt",
        help="This script will read a file with this name assuming it contains the major and minor version numbers in"
        " the format 'v1.2' or similar.",
    )

    parsed_args = parser.parse_args()
    main(
        version_txt_filename=parsed_args.version_txt_filename,
        major_minor_version_txt_filename=parsed_args.major_minor_version_txt_filename,
    )
