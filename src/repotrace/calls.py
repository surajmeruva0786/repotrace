"""Resolve source-backed calls through supported module-level bindings."""

import ast
from collections.abc import Iterator

from repotrace.imports import ImportBindings, ImportResolver
from repotrace.models import Diagnostic, Edge, ParsedModule, Symbol
from repotrace.scopes import FUNCTIONS, attribute_parts, scope_bindings, walk_scope

Function = ast.FunctionDef | ast.AsyncFunctionDef


def _callers(module: ParsedModule) -> Iterator[tuple[Function, Symbol]]:
    symbols = {
        (symbol.parent_id, symbol.qualified_name.rsplit(".", 1)[-1]): symbol
        for symbol in module.symbols if not symbol.ambiguous
    }
    parent = module.symbols[0].id
    for node in walk_scope(module.tree.body):
        if isinstance(node, FUNCTIONS):
            symbol = symbols.get((parent, node.name))
            if symbol is not None:
                yield node, symbol
        elif isinstance(node, ast.ClassDef):
            symbol = symbols.get((parent, node.name))
            if symbol is None:
                continue
            for member in walk_scope(node.body):
                if isinstance(member, FUNCTIONS):
                    method = symbols.get((symbol.id, member.name))
                    if method is not None:
                        yield member, method


class CallResolver:
    def __init__(self, modules: tuple[ParsedModule, ...], imports: ImportResolver) -> None:
        self._modules = {module.path: module for module in modules}
        self._imports = imports

    def _function(self, module: ParsedModule, name: str) -> Symbol | str:
        bindings = self._imports.bindings(module)
        writes = bindings.get(name, ())
        if bindings.get("*") or len(writes) > 1:
            return "ambiguous_binding"
        if not writes:
            return "external_or_missing"
        if isinstance(writes[0], FUNCTIONS) and not writes[0].decorator_list:
            symbol = self._imports.direct_symbol(module, name)
            if symbol is not None:
                return symbol
        return "unsupported_binding"

    def _target(
        self,
        module: ParsedModule,
        parts: tuple[str, ...],
        local: set[str],
        imported: ImportBindings,
    ) -> tuple[Symbol, str] | str:
        if not parts:
            return "unsupported_dispatch"
        root, *attributes = parts
        bindings = self._imports.bindings(module)
        writes = bindings.get(root, ())
        if bindings.get("*") or len(writes) > 1:
            return "ambiguous_binding"
        if root in local:
            return "ambiguous_binding" if writes else "unsupported_dispatch"

        if not writes or not isinstance(writes[0], (ast.Import, ast.ImportFrom)):
            if attributes:
                return "unsupported_dispatch"
            symbol = self._function(module, root)
            return symbol if isinstance(symbol, str) else (symbol, "local_function")

        binding = imported.get(root)
        if binding is None:
            return "unsupported_binding"
        imported_symbol, prefix = binding
        target_module = self._modules[imported_symbol.path]

        if not attributes and imported_symbol.kind == "function":
            name = imported_symbol.qualified_name.rsplit(".", 1)[-1]
            symbol = self._function(target_module, name)
            return symbol if isinstance(symbol, str) else (symbol, "imported_function")

        if (imported_symbol.kind != "module" or len(attributes) != len(prefix) + 1
                or tuple(attributes[:-1]) != prefix):
            return "unsupported_dispatch"
        for length in range(2, len(parts) + 1):
            reference = ".".join(parts[:length])
            if reference in local or reference in bindings:
                return "ambiguous_binding"
        name = attributes[-1]
        if target_module.is_package:
            member = self._imports.resolve_member(target_module, name)
            if isinstance(member, str):
                return member
            if member[0].kind != "function":
                return "unsupported_dispatch"
        symbol = self._function(target_module, name)
        return symbol if isinstance(symbol, str) else (symbol, "qualified_import")

    def resolve(
        self, module: ParsedModule, imported: ImportBindings
    ) -> tuple[list[Edge], list[Diagnostic]]:
        edges: list[Edge] = []
        diagnostics: list[Diagnostic] = []
        for function, caller in _callers(module):
            local = set(scope_bindings(function.body, function_scope=True))
            args = function.args
            local.update(arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs))
            local.update(arg.arg for arg in (args.vararg, args.kwarg) if arg is not None)
            for node in walk_scope(function.body):
                if not isinstance(node, ast.Call):
                    continue
                parts = attribute_parts(node.func)
                result = self._target(module, parts, local, imported)
                if isinstance(result, str):
                    reference = ".".join(parts) or "<call expression>"
                    diagnostics.append(Diagnostic(module.path, result, node.lineno, caller.id, reference))
                else:
                    target, method = result
                    edges.append(Edge(caller.id, target.id, "CALLS", module.path,
                                      node.lineno, node.col_offset + 1, method))
        return edges, diagnostics
