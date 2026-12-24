"""Command-line entry point for RepoTrace."""

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import asdict
from typing import TextIO

from repotrace.changes import LineRange, compare_commits
from repotrace.git_snapshots import GitSnapshotError
from repotrace.graph import DependencyGraph, build_graph
from repotrace.impact import build_impact, classification
from repotrace.indexer import index_repository
from repotrace.models import Diagnostic, Edge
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


def _print_evidence(graph: DependencyGraph, evidence: Iterable[Edge]) -> None:
    for edge in evidence:
        owner = graph.nodes[edge.source_id].qualified_name
        target = graph.nodes[edge.target_id].qualified_name
        print(f"     {owner} --{edge.kind}--> {target} [{edge.path}:{edge.line}:{edge.column}]")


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
            _print_evidence(graph, match.evidence)
        if not found:
            print("No results within the requested depth.")
        _print_diagnostics(graph.diagnostics)
    return 0


def _format_ranges(ranges: Iterable[LineRange]) -> str:
    return ", ".join(
        str(span.start_line) if span.start_line == span.end_line else f"{span.start_line}-{span.end_line}"
        for span in ranges
    )


def _impact(args: argparse.Namespace) -> int:
    try:
        changes = compare_commits(args.repo, args.base, args.head)
    except (GitSnapshotError, OSError) as error:
        print(f"repotrace: {error}", file=sys.stderr)
        return 1

    report = build_impact(changes, args.depth)
    if args.json:
        print(json.dumps(report.to_report(), indent=2))
        return 0

    status = "complete" if report.complete else "partial"
    print(f"Impact from {changes.base_commit} to {changes.head_commit}, depth {report.depth} ({status}).")
    print(f"Changed Python paths ({len(changes.paths)})")
    for path in changes.paths:
        print(f"  {path.status}  {path.path}")
    print(f"Changed symbols ({len(changes.changed_symbols)})")
    for change in changes.changed_symbols:
        symbol = change.symbol
        lines = []
        if change.base_lines:
            lines.append(f"base lines {_format_ranges(change.base_lines)}")
        if change.head_lines:
            lines.append(f"head lines {_format_ranges(change.head_lines)}")
        print(f"  {symbol.qualified_name} ({symbol.path}) [{' / '.join(lines)}]")
    if changes.removed_symbols:
        print(f"Removed symbols ({len(changes.removed_symbols)})")
        for symbol in changes.removed_symbols:
            print(f"  {symbol.qualified_name} ({symbol.path}:{symbol.start_line}-{symbol.end_line})")
    print(f"Potentially affected symbols ({len(report.affected)})")
    for match in report.affected:
        symbol = report.graph.nodes[match.node_id]
        print(f"  {classification(match.distance)} {match.distance}  "
              f"{symbol.qualified_name} ({symbol.path}:{symbol.start_line})")
        _print_evidence(report.graph, match.evidence)
    _print_diagnostics(report.diagnostics)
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
    impact = commands.add_parser("impact", help="Show potential impact between two Git commits.", allow_abbrev=False)
    impact.add_argument("repo", metavar="REPO", help="Path to a local Git repository.")
    impact.add_argument("--base", required=True, metavar="REV", help="Base commit revision.")
    impact.add_argument("--head", required=True, metavar="REV", help="Head commit revision.")
    impact.add_argument("--depth", type=_depth, default=3, metavar="N", help="Maximum distance (default 3).")
    impact.add_argument("--json", action="store_true", help="Export the impact report as JSON.")
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "impact":
        return _impact(args)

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
