"""Create the local demo commit on a clean Requests v2.32.5 checkout."""

import argparse
import os
import subprocess
from pathlib import Path

from measure_requests import BASE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    args = parser.parse_args()
    options = {
        "cwd": args.repository, "check": True, "capture_output": True, "timeout": 30,
    }
    head = subprocess.run(["git", "rev-parse", "HEAD"], **options).stdout.decode().strip()
    status = subprocess.run(["git", "status", "--porcelain"], **options).stdout
    if head != BASE or status:
        parser.error("use a clean checkout of the pinned Requests base")

    path = "src/requests/api.py"
    source = subprocess.run(["git", "show", f"{BASE}:{path}"], **options).stdout
    anchor = b"def request(method, url, **kwargs):\n"
    if source.count(anchor) != 1:
        raise ValueError("expected a single request wrapper in the pinned source")
    edit = anchor + b"    # RepoTrace demo edit inside the shared request wrapper.\n"
    (args.repository / path).write_bytes(source.replace(anchor, edit))
    subprocess.run(["git", "-c", "core.autocrlf=false", "add", "--", path], **options)
    subprocess.run(
        ["git", "-c", "user.name=RepoTrace Demo", "-c", "user.email=demo@example.invalid",
         "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}",
         "commit", "-qm", "Add RepoTrace benchmark marker"],
        env={**os.environ, "GIT_AUTHOR_DATE": "2026-12-26T00:00:00Z",
             "GIT_COMMITTER_DATE": "2026-12-26T00:00:00Z"},
        **options,
    )
    print(subprocess.run(["git", "rev-parse", "HEAD"], **options).stdout.decode().strip())


if __name__ == "__main__":
    main()
