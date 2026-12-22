"""Resolve supported Python imports against parsed repository modules."""

import ast
from collections import defaultdict

from repotrace.models import Diagnostic, Edge, ParsedModule, Symbol
from repotrace.scopes import DEFINITIONS, scope_bindings

ImportBindings = dict[str, tuple[Symbol, tuple[str, ...]]]


def _from_base(module: ParsedModule, node: ast.ImportFrom) -> str | None:
    if not node.level:
        return node.module
    name = module.import_name or ""
    package = name if module.is_package else name.rpartition(".")[0]
    parts = package.split(".") if package else []
    if node.level > len(parts):
        return None
    anchor = ".".join(parts[:len(parts) - node.level + 1])
    return f"{anchor}.{node.module}" if node.module else anchor


class ImportResolver:
    def __init__(self, modules: tuple[ParsedModule, ...]) -> None:
        self._modules: dict[str, list[ParsedModule]] = defaultdict(list)
        for module in modules:
            if module.import_name is not None:
                self._modules[module.import_name].append(module)
        self._bindings: dict[str, dict[str, list[ast.AST]]] = {}
        self._exports: dict[str, dict[str, Symbol]] = {}
        self._direct: dict[str, set[ast.stmt]] = {}

    def collisions(self) -> list[Diagnostic]:
        return [
            Diagnostic(module.path, "module_collision", owner_id=module.symbols[0].id, reference=name)
            for name, candidates in self._modules.items() if len(candidates) > 1
            for module in candidates
        ]

    def _lookup(self, name: str) -> ParsedModule | str:
        parts = name.split(".")
        for length in range(1, len(parts) + 1):
            candidates = self._modules.get(".".join(parts[:length]), [])
            if len(candidates) > 1:
                return "ambiguous_module"
            if not candidates or (length < len(parts) and not candidates[0].is_package):
                return "external_or_missing"
        return candidates[0]

    def bindings(self, module: ParsedModule) -> dict[str, list[ast.AST]]:
        if module.path not in self._bindings:
            self._bindings[module.path] = scope_bindings(module.tree.body)
            self._direct[module.path] = set(module.tree.body)
            direct = {node.name for node in module.tree.body if isinstance(node, DEFINITIONS)}
            self._exports[module.path] = {
                symbol.qualified_name.rsplit(".", 1)[-1]: symbol
                for symbol in module.symbols[1:]
                if symbol.parent_id == module.symbols[0].id and not symbol.ambiguous
                and symbol.qualified_name.rsplit(".", 1)[-1] in direct
            }
        return self._bindings[module.path]

    def direct_symbol(self, module: ParsedModule, name: str) -> Symbol | None:
        self.bindings(module)
        return self._exports[module.path].get(name)

    def resolve_member(
        self, module: ParsedModule, name: str, own_import: ast.ImportFrom | None = None
    ) -> tuple[Symbol, str] | str:
        bindings = self.bindings(module)
        writes = [node for node in bindings.get(name, ()) if node is not own_import]
        exported = self._exports[module.path].get(name)
        child = (
            self._lookup(f"{module.import_name}.{name}")
            if module.is_package else "external_or_missing"
        )
        if child == "ambiguous_module":
            return "ambiguous_binding" if writes else child
        # A package's direct import of its own child can bind that same child.
        if len(writes) == 1 and isinstance(writes[0], ast.ImportFrom):
            binding = writes[0]
            if (binding in self._direct[module.path]
                    and _from_base(module, binding) == module.import_name
                    and any(alias.name == name and alias.asname in (None, name) for alias in binding.names)):
                writes = []
        if bindings.get("*") or (writes and not isinstance(child, str)) or len(writes) > 1:
            return "ambiguous_binding"
        if writes:
            if exported is not None and isinstance(writes[0], DEFINITIONS):
                return exported, "from_symbol"
            return "unsupported_binding"
        if not isinstance(child, str):
            return child.symbols[0], "from_submodule"
        return child

    def resolve(self, module: ParsedModule) -> tuple[list[Edge], list[Diagnostic]]:
        edges, diagnostics, _ = self.resolve_with_bindings(module)
        return edges, diagnostics

    def resolve_with_bindings(
        self, module: ParsedModule
    ) -> tuple[list[Edge], list[Diagnostic], ImportBindings]:
        owner = module.symbols[0]
        edges: list[Edge] = []
        diagnostics: list[Diagnostic] = []
        imported: ImportBindings = {}
        direct = set(module.tree.body)

        def report(alias: ast.alias, reason: str, reference: str) -> None:
            diagnostics.append(Diagnostic(module.path, reason, alias.lineno, owner.id, reference))

        def link(alias: ast.alias, target: Symbol, method: str) -> None:
            edges.append(Edge(owner.id, target.id, "IMPORTS", module.path,
                              alias.lineno, alias.col_offset + 1, method))

        for node in ast.walk(module.tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            base = _from_base(module, node) if isinstance(node, ast.ImportFrom) else None
            for alias in node.names:
                reference = alias.name
                if isinstance(node, ast.ImportFrom):
                    prefix = "." * node.level + (node.module or "")
                    reference = prefix + ("." if node.module else "") + alias.name
                if node not in direct:
                    report(alias, "unsupported_import_scope", reference)
                elif alias.name == "*":
                    report(alias, "unsupported_wildcard_import", reference)
                elif isinstance(node, ast.Import):
                    target = self._lookup(alias.name)
                    if isinstance(target, str):
                        report(alias, target, reference)
                    else:
                        symbol = target.symbols[0]
                        parts = alias.name.split(".")
                        imported[alias.asname or parts[0]] = (symbol, () if alias.asname else tuple(parts[1:]))
                        link(alias, symbol, "import_module")
                elif base is None:
                    report(alias, "invalid_relative_import", reference)
                else:
                    target = self._lookup(base)
                    if isinstance(target, str):
                        report(alias, target, reference)
                        continue
                    if target is not module:
                        link(alias, target.symbols[0], "from_module")
                    member = self.resolve_member(target, alias.name, node if target is module else None)
                    if isinstance(member, str):
                        report(alias, member, reference)
                    else:
                        symbol, method = member
                        imported[alias.asname or alias.name] = (symbol, ())
                        link(alias, symbol, method)
        return edges, diagnostics, imported
