"""Command-line entry point for RepoTrace."""

import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="repotrace",
        description="Analyze dependencies and change impact in Python repositories.",
        allow_abbrev=False,
    )
    parser.parse_args(argv)
    parser.print_help()
    return 0
