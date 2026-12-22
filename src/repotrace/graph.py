"""Build the directed dependency graph and its versioned index report."""

from collections import defaultdict
from dataclasses import asdict, dataclass

from repotrace.calls import CallResolver
from repotrace.imports import ImportResolver
from repotrace.models import Diagnostic, Edge, RepositoryIndex, Symbol


@dataclass(frozen=True)
class DependencyGraph:
    nodes: dict[str, Symbol]
    edges: tuple[Edge, ...]
    forward: dict[str, tuple[Edge, ...]]
    reverse: dict[str, tuple[Edge, ...]]
    diagnostics: tuple[Diagnostic, ...]
    complete: bool

    def to_report(self) -> dict[str, object]:
        return {
            "schema_version": 1,
            "complete": self.complete,
            "nodes": [asdict(node) for node in self.nodes.values()],
            "edges": [asdict(edge) for edge in self.edges],
            "diagnostics": [asdict(item) for item in self.diagnostics],
        }


def build_graph(index: RepositoryIndex) -> DependencyGraph:
    nodes = {
        symbol.id: symbol
        for module in sorted(index.modules, key=lambda module: module.path)
        for symbol in module.symbols
    }
    imports = ImportResolver(index.modules)
    calls = CallResolver(index.modules, imports)
    diagnostics = [*index.diagnostics, *imports.collisions()]
    edges: set[Edge] = set()
    for module in index.modules:
        import_edges, unresolved, bindings = imports.resolve_with_bindings(module)
        edges.update(import_edges)
        diagnostics.extend(unresolved)
        call_edges, unresolved = calls.resolve(module, bindings)
        edges.update(call_edges)
        diagnostics.extend(unresolved)

    ordered_edges = tuple(sorted(edges, key=lambda edge: (
        edge.path, edge.line, edge.column, edge.source_id, edge.target_id,
        edge.kind, edge.resolution_method,
    )))
    diagnostics.sort(key=lambda item: (
        item.path, item.line or 0, item.reason, item.reference or "", item.owner_id or "",
    ))
    forward: dict[str, list[Edge]] = defaultdict(list)
    reverse: dict[str, list[Edge]] = defaultdict(list)
    for edge in ordered_edges:
        forward[edge.source_id].append(edge)
        reverse[edge.target_id].append(edge)

    return DependencyGraph(
        nodes, ordered_edges,
        {node_id: tuple(items) for node_id, items in forward.items()},
        {node_id: tuple(items) for node_id, items in reverse.items()},
        tuple(diagnostics), index.complete,
    )
