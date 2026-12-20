"""Source records shared by discovery, parsing, and dependency analysis."""

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Diagnostic:
    path: str
    reason: str
    line: int | None = None
    owner_id: str | None = None
    reference: str | None = None


@dataclass(frozen=True)
class Symbol:
    id: str
    kind: str
    qualified_name: str
    path: str
    start_line: int
    end_line: int
    parent_id: str | None = None
    is_async: bool = False
    ambiguous: bool = False


@dataclass(frozen=True)
class Edge:
    source_id: str
    target_id: str
    kind: str
    path: str
    line: int
    column: int
    resolution_method: str


@dataclass(frozen=True)
class ParsedModule:
    path: str
    import_name: str | None
    is_package: bool
    tree: ast.Module
    symbols: tuple[Symbol, ...]


@dataclass(frozen=True)
class RepositoryIndex:
    modules: tuple[ParsedModule, ...]
    diagnostics: tuple[Diagnostic, ...]

    @property
    def complete(self) -> bool:
        return all(
            diagnostic.reason in {"excluded_path", "ambiguous_binding"}
            for diagnostic in self.diagnostics
        )
