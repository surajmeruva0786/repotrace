"""AST traversal and conservative binding collection for one lexical scope."""

import ast
from collections import defaultdict
from collections.abc import Iterator

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DEFINITIONS = (*FUNCTIONS, ast.ClassDef)
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def attribute_parts(node: ast.AST) -> tuple[str, ...]:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ()
    return (node.id, *reversed(parts))


def walk_scope(body: list[ast.stmt], *, binding_scan: bool = False) -> Iterator[ast.AST]:
    pending: list[ast.AST] = list(reversed(body))
    while pending:
        node = pending.pop()
        yield node
        if not binding_scan and isinstance(node, (*DEFINITIONS, ast.Lambda, *COMPREHENSIONS)):
            continue
        children = []
        for field, value in ast.iter_fields(node):
            if field == "body" and isinstance(node, (*DEFINITIONS, ast.Lambda)):
                continue
            if field == "target" and isinstance(node, ast.comprehension):
                continue
            if isinstance(value, ast.AST):
                children.append(value)
            elif isinstance(value, list):
                children.extend(child for child in value if isinstance(child, ast.AST))
        pending.extend(reversed(children))


def scope_bindings(
    body: list[ast.stmt], *, function_scope: bool = False
) -> dict[str, list[ast.AST]]:
    bindings: dict[str, list[ast.AST]] = defaultdict(list)
    for node in walk_scope(body, binding_scan=True):
        if isinstance(node, DEFINITIONS):
            bindings[node.name].append(node)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bindings[node.id].append(node)
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
            parts = attribute_parts(node)
            if parts:
                bindings[".".join(parts)].append(node)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                bindings[alias.asname or alias.name.split(".", 1)[0]].append(node)
        elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            bindings[node.name].append(node)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            bindings[node.rest].append(node)
        elif function_scope and isinstance(node, (ast.Global, ast.Nonlocal)):
            for name in node.names:
                bindings[name].append(node)
    return dict(bindings)
