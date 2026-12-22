"""Command-line entry point for RepoTrace."""

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import asdict
from typing import TextIO

from repotrace.graph import DependencyGraph, build_graph
from repotrace.indexer import index_repository
from repotrace.models import Diagnostic
from repotrace.traversal import traverse


def _depth(value: str) -> int:
    try:
        depth = int(value)
        if depth >= 0:
            return depth
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("depth must be a nonnegative integer")


def _print_diagnostics(diagnostics: Iterable[Diagnostic], *, file: TextIO | None = None) -> None:
    for item in diagnostics:
        location = f"{item.path}:{item.line}" if item.line is not None else item.path
        reference = f" ({item.reference})" if item.reference is not None else ""
        print(f"{location}: {item.reason}{reference}", file=file)


def _query(graph: DependencyGraph, args: argparse.Namespace) -> int:
    exact = graph.nodes.get(args.symbol)
    candidates = [exact] if exact else [
        node for node in graph.nodes.values() if node.qualified_name == args.symbol
    ]
    if len(candidates) != 1:
        if candidates:
            print(f"repotrace: ambiguous symbol {args.symbol!r}. Use a graph ID:", file=sys.stderr)
            for node in candidates:
                print(f"  {node.path}:{node.start_line}  {node.id}", file=sys.stderr)
        else:
            print(f"repotrace: unknown symbol {args.symbol!r}", file=sys.stderr)
        if not graph.complete:
            print("repotrace: the repository scan is partial", file=sys.stderr)
            _print_diagnostics(graph.diagnostics, file=sys.stderr)
        return 2

    seed = candidates[0]
    matches = traverse(graph, (seed.id,), args.depth, reverse=args.command == "dependents")
    if args.json:
        report = {
            "schema_version": 1,
            "complete": graph.complete,
            "query": {"command": args.command, "symbol": asdict(seed), "depth": args.depth},
            "results": [
                {"symbol": asdict(graph.nodes[match.node_id]), "distance": match.distance,
                 "evidence": [asdict(edge) for edge in match.evidence]}
                for match in matches
            ],
            "diagnostics": [asdict(item) for item in graph.diagnostics],
        }
        print(json.dumps(report, indent=2))
    else:
        status = "complete" if graph.complete else "partial"
        print(f"{args.command.capitalize()} for {seed.qualified_name} ({seed.path}:{seed.start_line}), "
              f"depth {args.depth} ({status}).")
        found = False
        for match in matches:
            found = True
            node = graph.nodes[match.node_id]
            print(f"  {match.distance}  {node.qualified_name} ({node.path}:{node.start_line})")
            for edge in match.evidence:
                owner = graph.nodes[edge.source_id].qualified_name
                target = graph.nodes[edge.target_id].qualified_name
                print(f"     {owner} --{edge.kind}--> {target} [{edge.path}:{edge.line}:{edge.column}]")
        if not found:
            print("No results within the requested depth.")
        _print_diagnostics(graph.diagnostics)
    return 0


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
    for name, help_text in (
        ("dependencies", "Find symbols this symbol depends on."),
        ("dependents", "Find symbols that depend on this symbol."),
    ):
        query = commands.add_parser(name, help=help_text, allow_abbrev=False)
        query.add_argument("repo", metavar="REPO", help="Path to a local repository.")
        query.add_argument("symbol", metavar="SYMBOL", help="Graph ID or unique qualified name.")
        query.add_argument("--depth", type=_depth, default=3, metavar="N", help="Maximum distance (default 3).")
        query.add_argument("--json", action="store_true", help="Export the query result as JSON.")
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
    if args.command != "index":
        return _query(graph, args)

    if args.json:
        print(json.dumps(graph.to_report(), indent=2))
    else:
        status = "complete" if graph.complete else "partial"
        call_count = sum(edge.kind == "CALLS" for edge in graph.edges)
        import_count = len(graph.edges) - call_count
        print(f"Indexed {len(repository.modules)} Python files and {len(graph.nodes)} symbols "
              f"({status}). Edges by kind (IMPORTS={import_count}, CALLS={call_count}).")
        _print_diagnostics(graph.diagnostics)
    return 0
