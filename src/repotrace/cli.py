"""Command-line entry point for RepoTrace."""

import argparse
import json
import sys

from repotrace.graph import build_graph
from repotrace.indexer import index_repository


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="repotrace",
        description="Analyze dependencies and change impact in Python repositories.",
        allow_abbrev=False,
    )
    commands = parser.add_subparsers(dest="command")
    index = commands.add_parser("index", help="Index a local Python repository.", allow_abbrev=False)
    index.add_argument("repo", metavar="REPO", help="Path to a local repository.")
    index.add_argument("--json", action="store_true", help="Export the versioned graph as JSON.")
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    try:
        repository = index_repository(args.repo)
    except (OSError, RuntimeError):
        print("repotrace: could not open the repository directory", file=sys.stderr)
        return 1

    graph = build_graph(repository)
    if args.json:
        print(json.dumps(graph.to_report(), indent=2))
    else:
        status = "complete" if graph.complete else "partial"
        call_count = sum(edge.kind == "CALLS" for edge in graph.edges)
        import_count = len(graph.edges) - call_count
        print(f"Indexed {len(repository.modules)} Python files and {len(graph.nodes)} symbols "
              f"({status}). Edges by kind (IMPORTS={import_count}, CALLS={call_count}).")
        for item in graph.diagnostics:
            location = f"{item.path}:{item.line}" if item.line is not None else item.path
            reference = f" ({item.reference})" if item.reference is not None else ""
            print(f"{location}: {item.reason}{reference}")
    return 0
