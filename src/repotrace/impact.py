"""Build a source-backed impact report from two commit snapshots."""

from dataclasses import asdict, dataclass

from repotrace.changes import CommitChanges
from repotrace.graph import DependencyGraph, build_graph
from repotrace.models import Diagnostic
from repotrace.traversal import ReachableSymbol, traverse


def classification(distance: int) -> str:
    return "direct" if distance == 1 else "indirect"


@dataclass(frozen=True)
class ImpactReport:
    changes: CommitChanges
    graph: DependencyGraph
    depth: int
    affected: tuple[ReachableSymbol, ...]
    diagnostics: tuple[Diagnostic, ...]

    @property
    def complete(self) -> bool:
        return self.changes.complete and self.graph.complete

    def to_report(self) -> dict[str, object]:
        return {
            "schema_version": 1,
            "complete": self.complete,
            "base_commit": self.changes.base_commit,
            "head_commit": self.changes.head_commit,
            "depth": self.depth,
            "changed_paths": [asdict(path) for path in self.changes.paths],
            "changed_symbols": [asdict(change) for change in self.changes.changed_symbols],
            "removed_symbols": [asdict(symbol) for symbol in self.changes.removed_symbols],
            "affected_symbols": [
                {
                    "symbol": asdict(self.graph.nodes[match.node_id]),
                    "distance": match.distance,
                    "classification": classification(match.distance),
                    "changed_symbol_id": match.evidence[-1].target_id,
                    "evidence": [asdict(edge) for edge in match.evidence],
                }
                for match in self.affected
            ],
            "diagnostics": [asdict(item) for item in self.diagnostics],
        }


def build_impact(changes: CommitChanges, depth: int = 3) -> ImpactReport:
    graph = build_graph(changes.head_index)
    seeds = (change.symbol.id for change in changes.changed_symbols)
    affected = tuple(traverse(graph, seeds, depth, reverse=True))
    diagnostics = tuple(sorted({*changes.diagnostics, *graph.diagnostics}, key=lambda item: (
        item.path, item.line or 0, item.reason, item.reference or "", item.owner_id or "",
    )))
    return ImpactReport(changes, graph, depth, affected, diagnostics)
