# RepoTrace architecture

## Local indexing

[`index_repository`](src/repotrace/indexer.py) returns parsed modules, symbols, and diagnostics. It discovers source paths, reads bounded byte sequences, assigns module names, and extracts lexical definitions. The [development guide](DEVELOPMENT.md#day-2-local-indexing) shows how to call it and configure its limits.

[`scanner.py`](src/repotrace/scanner.py) processes local `.py` files in repository-relative path order. It prunes configured exclusions and skips symbolic links, Windows junctions, other reparse points, and non-regular Python files. It checks path components before reading and compares the opened file's identity with the directory entry. Run the scan against a stable checkout. Changes detected during a read produce a diagnostic.

[`parser.py`](src/repotrace/parser.py) detects a source encoding from the bytes, decodes the file, and parses it against the Python 3.11 grammar using `ast.parse`. The operation uses the source as data. Each successfully parsed module retains its AST for later import and call analysis. [Python source encoding detection](https://docs.python.org/3.11/library/tokenize.html#tokenize.detect_encoding) · [Python AST parsing](https://docs.python.org/3.11/library/ast.html#ast.parse)

## Module names and symbol identity

The repository root supplies the flat import layout. A top-level `src/` directory supplies a second import root when that directory lacks its own `__init__.py`. Package directories beneath either import root require `__init__.py`. Files under non-package directories still have symbols and display names. Their `import_name` is `None`, so they can be omitted from the import lookup.

Each module, class, function, and method has an ID, a kind, a qualified name, a relative path, a source span, and its parent ID where applicable. The parser marks async definitions and includes decorators in the definition span. It follows lexical scope through nested definitions and control-flow bodies. Span endpoints use inclusive one-based line numbers, with `1–1` for an empty module.

Stable IDs encode the relative path, kind, and qualified name as a JSON array. Line offsets are separate, so they can change while a definition retains its ID. Repeated names within a lexical scope add source-order ordinals and produce `ambiguous_binding` diagnostics. Ordinals also distinguish descendants of repeated definitions. The `ambiguous` flag identifies symbols whose ordinal-based IDs are unsuitable for matching across commits.

## Import resolution and dependency graph

[`ImportResolver`](src/repotrace/imports.py) looks up parsed modules by import name. It requires a unique match for each dotted prefix and target. Colliding names produce diagnostics on each candidate path, and imports through a colliding prefix remain unresolved. Relative imports derive their anchor from the owning module's regular package. [Python import statement reference](https://docs.python.org/3.11/reference/simple_stmts.html#the-import-statement)

The resolver handles imports directly in the module body, including aliases. `import pkg.mod` targets the named module. `from pkg.mod import name` records the declaring module as a dependency and can also target a unique unconditional definition or a known child module. When a package imports its own member, the `from` base omits the redundant self-edge. Competing bindings, deferred import forms, and external or missing modules produce diagnostics. The resolver inspects repository ASTs and leaves runtime import behavior outside its scope.

[`build_graph`](src/repotrace/graph.py) stores symbols by ID and builds forward and reverse adjacency from the same ordered edges. Each `IMPORTS` edge points from the dependent module to its dependency. Containment uses `parent_id`. Import evidence refers to the imported name in its statement, with a one-based line and one-based UTF-8 byte column. Distinct import sites keep distinct edges.

Diagnostics carry a relative path, a reason, and source or owner information when available. The `complete` flag describes source coverage. Expected exclusions, unresolved relationships, and ambiguous bindings can appear in a complete report. Limits, unreadable inputs, links, and parse failures mark it partial.

## Direct call resolution

[`CallResolver`](src/repotrace/calls.py) visits the bodies of module-level functions and methods of module-level classes, including async definitions. A bare call can target a unique unconditional function in the same module or a directly imported function, including an alias. A qualified call can target a function through a resolved module binding such as `mod.f()` or `pkg.mod.f()`. The call pass uses the bindings returned by import resolution.

The resolver collects parameters and potential bindings across the whole caller scope before resolving any call. Later assignments, conditional writes, and competing global names can block resolution. Explicit writes or deletions along a qualified receiver path can also block it. Calls to decorated targets, arbitrary receivers such as `self.f()` and `obj.f()`, and higher-order dispatch remain unresolved. Calls inside nested functions, lambdas, comprehensions, and decorator expressions are outside the scanned caller scopes. [Python name binding rules](https://docs.python.org/3.11/reference/executionmodel.html#binding-of-names)

A `CALLS` edge points from the caller symbol to the target function. Evidence uses the start of the call expression, with a one-based line and one-based UTF-8 byte column. The resolution method is `local_function`, `imported_function`, or `qualified_import`. Both edge kinds share the same forward and reverse adjacency.

## Dependency traversal

[`traverse`](src/repotrace/traversal.py) uses a `deque` for breadth-first search. `dependencies` follows outgoing `IMPORTS` and `CALLS` edges. `dependents` follows incoming edges. The search marks each node when it is queued, so cycles terminate and each result appears once at its shortest distance. The start symbol is excluded from the results.

Each visit keeps the first evidence edge that reached the node. The graph's stable edge order determines which shortest path wins when distances tie. Evidence retains original edge direction, so a dependency path runs from the queried symbol to the result, and a dependent path runs from the result to the queried symbol. Each edge includes its source path, line, column, and resolution method.

The search uses O(V + E) time over discovered nodes and examined edges and O(V) queue and predecessor space. Materializing each evidence path adds time and output space proportional to its length. The traversal accepts multiple seeds for commit impact.

## Git snapshots and changed symbols

`GitSnapshots` resolves both revisions to commit IDs, reads NUL-delimited paths and tree entries, and reads selected regular-file blobs by object ID in batches. Git commands use explicit arguments, timeouts, and output limits. Source bytes come from commit objects. The comparison reads the head sources for graph construction and parses changed paths from the base. Both sides use the scanner's file and byte limits. [Git snapshot reader](src/repotrace/git_snapshots.py) · [Git cat-file documentation](https://git-scm.com/docs/git-cat-file)

`compare_commits` diffs decoded source lines and maps each removed line to the base AST and each added line to the head AST. The innermost definition owns a changed line, including decorator lines. The module owns lines outside definitions. Deleted lines in surviving definitions use the definition's stable head ID. Fully removed definitions retain their old source spans and receive diagnostics. Repeated names with ordinal-based IDs receive an ambiguity diagnostic when their changed lines cannot be matched reliably. [Changed-symbol mapper](src/repotrace/changes.py)

Renames appear as a removal and an addition. Git tree and change metadata are capped at 24 MiB per command, and each Git command has a 30-second timeout. A decoded line diff is skipped above two million base-by-head line pairs per file or ten million per comparison. Skipped diffs add a `diff_limit` diagnostic and mark the comparison partial.

## Commit impact

`build_impact` builds the dependency graph from the parsed head snapshot. Changed head symbol IDs seed one reverse breadth-first traversal. Each reachable symbol appears once at its shortest distance to any seed. Distance one is direct impact. Longer paths are indirect. When paths tie, the stable seed and edge order selects the evidence path. [Impact report builder](src/repotrace/impact.py)

Each result records the changed symbol at the end of its evidence path. The path retains the original edge direction, from dependent to dependency, with head-commit source locations. Removed symbols retain their base spans and appear alongside comparison diagnostics. The completeness flag includes source coverage and change-mapping limits.

## Local impact workspace

The React and TypeScript workspace is built with Vite and served by an optional FastAPI adapter. The launcher binds to `127.0.0.1` and fixes the repository at startup. The host check accepts loopback names, and the comparison route checks supplied browser origins against the request origin. Requests supply commit revisions and depth. [Local adapter](src/repotrace/web.py)

`GET /api/repository` returns the display name. `POST /api/impact` calls the shared commit comparison and impact functions. Its response carries the CLI's version 1 JSON report in `report` and a lookup of evidence node IDs to qualified names in `labels`. The UI filters report rows and renders the engine's ordered evidence with file, line, and column. [Workspace source](frontend/src/main.tsx)

The evidence graph renders the selected result's ordered edges as a directed path from the dependent to the changed symbol. Nodes and edge labels are keyboard-operable buttons. An edge selection shows the relationship and exact source location. Node inspection opens the corresponding result or changed-line details. The browser uses the evidence already present in the report. [Evidence graph source](frontend/src/EvidenceGraph.tsx)

`POST /api/neighborhood` accepts a selected symbol ID and the impact report's full head commit ID. It indexes that commit with the same snapshot reader and bounds used by impact analysis. Both branches reuse the CLI's depth-1 traversal and result serialization, so each neighbor has a single evidence edge in its original direction. The browser renders the branches beneath the selected node's details and reveals further rows on demand. [Local adapter](src/repotrace/web.py) · [Nearby dependencies](frontend/src/NearbyDependencies.tsx)
