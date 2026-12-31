"""Create a small two-commit repository for the README quickstart."""

import argparse
import os
import subprocess
from pathlib import Path


def git(repository: Path, *args: str) -> None:
    subprocess.run(
        [
            "git", "-c", "user.name=RepoTrace Demo", "-c", "user.email=demo@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", f"core.hooksPath={os.devnull}", *args,
        ],
        cwd=repository, check=True, timeout=30,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="New directory for the demo repository")
    args = parser.parse_args()
    repository = args.repository
    try:
        repository.mkdir()
    except FileExistsError:
        parser.error("choose a new demo directory")

    package = repository / "demo"
    package.mkdir()
    (package / "__init__.py").touch()
    leaf = package / "leaf.py"
    leaf.write_bytes(b"def compute():\n    return 1\n")
    (package / "service.py").write_bytes(
        b"from .leaf import compute as run\ndef process():\n    return run()\n",
    )
    (package / "api.py").write_bytes(
        b"import demo.service as service\ndef handle():\n    return service.process()\n",
    )
    git(repository, "init", "-q")
    git(repository, "add", "--", "demo")
    git(repository, "commit", "-qm", "Create demo caller chain")

    leaf.write_bytes(b"def compute():\n    return 2\n")
    git(repository, "add", "--", "demo/leaf.py")
    git(repository, "commit", "-qm", "Change the leaf function")


if __name__ == "__main__":
    main()
