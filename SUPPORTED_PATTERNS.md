# Supported analysis patterns

## Source and symbols

- RepoTrace analyzes local `.py` files with the Python 3.11 grammar, including when the CLI runs on a newer interpreter. It reads source encodings from Python encoding declarations or a UTF-8 BOM.
- Module lookup supports the repository root, a top-level `src/` import root, and regular packages with `__init__.py`. Files outside regular packages can still contribute symbols. Namespace-package resolution is outside this release's scope.
- Symbol extraction covers modules, classes, functions, and methods, including async functions, nested definitions, and decorator-inclusive definition spans. IDs use the relative path, kind, and qualified name. Repeated definitions receive distinct ordinals and ambiguity diagnostics.

## Imports and calls

| Pattern | Analysis |
| --- | --- |
| `import pkg.mod`, `import pkg.mod as alias` | Resolves the named local module when its import path is unique. |
| `from pkg.mod import f as run`, `from .mod import f`, `from .. import sibling` | Resolves the declaring module and, where supported, the unique definition or child module. |
| `f()` or `run()` | Resolves a unique unconditional same-module function or a directly imported function. |
| `alias.f()` or `pkg.mod.f()` | Resolves a function through a known module import. |

The import pass supports unconditional module-level statements. Conditional, scoped, and wildcard imports receive diagnostics. Re-export chains and external package resolution are outside the supported subset.

The call pass scans module-level function bodies and methods of module-level classes, including async definitions. Competing bindings, parameters, and assignments can block a name across the entire caller scope. Decorated targets, higher-order calls, and dispatch through receivers such as `self.f()` and `obj.f()` remain unresolved. Calls inside nested functions, lambdas, comprehensions, and decorators are outside the scanned scopes.

## Git changes and impact

- `impact` accepts two commit revisions and examines tracked regular Python blobs. Line changes map to the innermost definition in the corresponding snapshot, with the module as fallback for lines outside definitions.
- A deleted line in a surviving symbol can seed impact through the symbol's stable head ID. A removed definition retains its base location. Moves appear as additions and removals. Working-tree changes and the base caller graph are outside the analysis.
- The head graph reports potential impact through supported `IMPORTS` and `CALLS` edges. A result at distance 1 is direct. Greater distances are indirect. The evidence uses the original edge direction from dependent to dependency.
- The `complete` flag describes source coverage within the configured scope. Unresolved relationships can appear in a complete report. Skipped inputs and comparison limits are visible in diagnostics. See the [graph and snapshot architecture](ARCHITECTURE.md) and [scan limits](DEVELOPMENT.md#day-2-local-indexing).
