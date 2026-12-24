"""Decode Python source, parse its AST, and extract lexical definitions."""

import ast
import json
import tokenize
from collections import Counter
from collections.abc import Iterator
from io import BytesIO

from repotrace.models import Diagnostic, ParsedModule, Symbol

Definition = ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
OrdinalPath = tuple[tuple[int, int], ...]


def _symbol_id(
    path: str, kind: str, qualified_name: str, ordinals: OrdinalPath = ()
) -> str:
    base = (path, kind, qualified_name)
    key = (*base, ordinals) if ordinals else base
    return json.dumps(key, ensure_ascii=False, separators=(",", ":"))


def _definitions(body: list[ast.stmt]) -> Iterator[Definition]:
    pending: list[ast.AST] = list(reversed(body))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node
        else:
            pending.extend(reversed(list(ast.iter_child_nodes(node))))


def _collect_symbols(
    parent: Symbol,
    body: list[ast.stmt],
    depth: int,
    ordinals: OrdinalPath,
    source_lines: list[str],
    symbols: list[Symbol],
    diagnostics: list[Diagnostic],
) -> None:
    definitions = list(_definitions(body))
    counts = Counter(node.name for node in definitions)
    occurrences: Counter[str] = Counter()
    for node in definitions:
        occurrences[node.name] += 1
        repeated = counts[node.name] > 1
        symbol_ordinals = (*ordinals, (depth, occurrences[node.name])) if repeated else ordinals
        if isinstance(node, ast.ClassDef):
            kind = "class"
        else:
            kind = "method" if parent.kind == "class" else "function"

        qualified_name = f"{parent.qualified_name}.{node.name}"
        start_line = node.lineno
        if node.decorator_list:
            start_line = node.decorator_list[0].lineno
            # A parenthesized decorator's AST location may start below its @.
            while not source_lines[start_line - 1].lstrip().startswith("@"):
                start_line -= 1
        symbol = Symbol(
            id=_symbol_id(parent.path, kind, qualified_name, symbol_ordinals),
            kind=kind,
            qualified_name=qualified_name,
            path=parent.path,
            start_line=start_line,
            end_line=node.end_lineno or node.lineno,
            parent_id=parent.id,
            is_async=isinstance(node, ast.AsyncFunctionDef),
            ambiguous=bool(symbol_ordinals),
        )
        symbols.append(symbol)
        if repeated:
            diagnostics.append(Diagnostic(
                parent.path, "ambiguous_binding", node.lineno, parent.id, node.name
            ))
        _collect_symbols(
            symbol, node.body, depth + 1, symbol_ordinals, source_lines, symbols, diagnostics
        )


def parse_module(
    path: str, data: bytes, qualified_name: str, import_name: str | None, is_package: bool
) -> tuple[ParsedModule | None, list[Diagnostic]]:
    """Parse source bytes without importing or executing the module."""
    source = decode_source(path, data)
    if isinstance(source, Diagnostic):
        return None, [source]
    return parse_source(path, source, qualified_name, import_name, is_package)


def decode_source(path: str, data: bytes) -> str | Diagnostic:
    try:
        encoding, _ = tokenize.detect_encoding(BytesIO(data).readline)
        source = data.decode(encoding)
    except (SyntaxError, UnicodeError, LookupError) as error:
        return Diagnostic(path, "encoding_error", getattr(error, "lineno", None))
    return source.replace("\r\n", "\n").replace("\r", "\n")


def parse_source(
    path: str, source: str, qualified_name: str, import_name: str | None, is_package: bool
) -> tuple[ParsedModule | None, list[Diagnostic]]:
    try:
        tree = ast.parse(source, filename=path, feature_version=(3, 11))
    except SyntaxError as error:
        return None, [Diagnostic(path, "syntax_error", error.lineno)]
    except RecursionError:
        return None, [Diagnostic(path, "parser_limit")]

    line_count = max(1, source.count("\n") + int(not source.endswith("\n")))
    module = Symbol(
        id=_symbol_id(path, "module", qualified_name),
        kind="module",
        qualified_name=qualified_name,
        path=path,
        start_line=1,
        end_line=line_count,
    )
    symbols = [module]
    diagnostics: list[Diagnostic] = []
    _collect_symbols(module, tree.body, 0, (), source.split("\n"), symbols, diagnostics)
    return ParsedModule(path, import_name, is_package, tree, tuple(symbols)), diagnostics
