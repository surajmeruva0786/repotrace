# RepoTrace architecture

## Local indexing

[`index_repository`](src/repotrace/indexer.py) returns parsed modules, symbols, and diagnostics. It discovers source paths, reads bounded byte sequences, assigns module names, and extracts lexical definitions. The [development guide](DEVELOPMENT.md#day-2-local-indexing) shows how to call it and configure its limits.

[`scanner.py`](src/repotrace/scanner.py) processes local `.py` files in repository-relative path order. It prunes configured exclusions and skips symbolic links, Windows junctions, other reparse points, and non-regular Python files. It checks path components before reading and compares the opened file's identity with the directory entry. Run the scan against a stable checkout. Changes detected during a read produce a diagnostic.

[`parser.py`](src/repotrace/parser.py) detects a source encoding from the bytes, decodes the file, and parses it against the Python 3.11 grammar using `ast.parse`. The operation uses the source as data. Each successfully parsed module retains its AST for later import and call analysis. [Python source encoding detection](https://docs.python.org/3.11/library/tokenize.html#tokenize.detect_encoding) · [Python AST parsing](https://docs.python.org/3.11/library/ast.html#ast.parse)

## Module names and symbol identity

The repository root supplies the flat import layout. A top-level `src/` directory supplies a second import root when that directory lacks its own `__init__.py`. Package directories beneath either import root require `__init__.py`. Files under non-package directories still have symbols and display names. Their `import_name` is `None`, so they can be omitted from the import lookup.

Each module, class, function, and method has an ID, a kind, a qualified name, a relative path, a source span, and its parent ID where applicable. The parser marks async definitions and includes decorators in the definition span. It follows lexical scope through nested definitions and control-flow bodies. Span endpoints use inclusive one-based line numbers, with `1–1` for an empty module.

Stable IDs encode the relative path, kind, and qualified name as a JSON array. Line offsets are separate, so they can change while a definition retains its ID. Repeated names within a lexical scope add source-order ordinals and produce `ambiguous_binding` diagnostics. Ordinals also distinguish descendants of repeated definitions. The `ambiguous` flag identifies symbols whose ordinal-based IDs are unsuitable for matching across commits.

## Diagnostics and graph handoff

Diagnostics carry a relative path, a reason, and source or owner information when available. Expected exclusions and repeated bindings remain visible in a complete index. Limits, unreadable inputs, links, and parse failures mark it partial. Unaffected files still contribute symbols when they fall within the scan budgets.

Day 3 builds the module lookup, resolves imports, and adds graph output. Dependency edges will point from the dependent to its dependency, with lexical containment represented by `parent_id`. See the [technical design](ROADMAP.md#technical-design) for the remaining graph and CLI contract.
