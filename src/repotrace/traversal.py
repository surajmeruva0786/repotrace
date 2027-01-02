"""Depth-limited breadth-first traversal of dependency evidence."""

from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass

from repotrace.graph import DependencyGraph
from repotrace.models import Edge


@dataclass(frozen=True)
class ReachableSymbol:
    node_id: str
    distance: int
    evidence: tuple[Edge, ...]

    def to_report(self, graph: DependencyGraph) -> dict[str, object]:
        return {
            "symbol": asdict(graph.nodes[self.node_id]),
            "distance": self.distance,
            "evidence": [asdict(edge) for edge in self.evidence],
        }


def traverse(
    graph: DependencyGraph,
    seeds: Iterable[str],
    max_depth: int,
    *,
    reverse: bool = False,
) -> Iterator[ReachableSymbol]:
    """Yield reachable non-seeds with one shortest path in original edge direction."""
    if max_depth < 0:
        raise ValueError("Depth must be nonnegative")

    parents: dict[str, Edge | None] = dict.fromkeys(seeds)
    queue = deque((node, 0) for node in parents)
    adjacency = graph.reverse if reverse else graph.forward

    while queue:
        node, distance = queue.popleft()
        if distance == max_depth:
            continue
        for edge in adjacency.get(node, ()):
            if edge.kind not in {"IMPORTS", "CALLS"}:
                continue
            adjacent = edge.source_id if reverse else edge.target_id
            if adjacent in parents:
                continue

            parents[adjacent] = edge
            queue.append((adjacent, distance + 1))

            path = []
            step = adjacent
            while (parent := parents[step]) is not None:
                path.append(parent)
                step = parent.target_id if reverse else parent.source_id
            if not reverse:
                path.reverse()
            yield ReachableSymbol(adjacent, distance + 1, tuple(path))
