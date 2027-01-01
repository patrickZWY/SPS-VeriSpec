"""Remove user profile directories from validation reports and replay text."""

import re

# Match Unix home directories and Windows profiles, including escaped separators.
HOME_PATH = re.compile(
    r"(?<![\w./\\-])(?:file://)?"
    r"(?:(?:[a-zA-Z]:|/mnt/[a-z])[/\\]{1,2}(?i:users)|/(?:home|Users))"
    r"""[/\\]{1,2}[^/\\\r\n"`:]+"""
)


def redact_home_paths(text: str) -> str:
    return HOME_PATH.sub("~", text)


def check_tracked_files() -> int:
    """Report locations only. Matched text may contain personal information."""
    import os
    import subprocess
    from pathlib import Path

    files = subprocess.check_output(["git", "ls-files", "-z"])
    failed = False
    for raw in files.split(b"\0"):
        if not raw:
            continue
        path = Path(os.fsdecode(raw))
        if path.is_symlink() or not path.is_file():
            continue
        for number, line in enumerate(path.read_bytes().splitlines(), start=1):
            if HOME_PATH.search(line.decode("utf-8", errors="replace")):
                print(f"{path}:{number} contains a user profile path")
                failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(check_tracked_files())
