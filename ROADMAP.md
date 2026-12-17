# RepoTrace v0.1 ten-day delivery plan

**Status** — Proposed for approval. Implementation has yet to begin.

**Schedule** — December 17–26, 2026, inclusive, in India Standard Time. Each row is due by the end of its listed date. The plan assumes 24 focused hours across the ten days and approval in time to start on December 17. Shift the dates together if the start date changes. Days 1–3 are the eight-hour foundation milestone.

**Day 10 outcome** — A cleanly installable Python CLI that can answer “What may depend on the Python code changed between these two commits, and what source evidence supports that?” A user can reproduce the answer on an included fixture and inspect a separate, measured example from a public repository.

**Day 1 setup** — The current shell defaults to Python 3.9.6. Provision a Python 3.11+ interpreter before creating the project environment.

## Daily deadlines

| Day and deadline (IST) | Time | Build | Acceptance check |
| --- | ---: | --- | --- |
| 1 · Thu Dec 17 | 2 h | Confirm the supported patterns and CLI below. Set up Python 3.11+, packaging, `argparse`, pytest, and a tiny Git fixture design. | In a fresh virtual environment, install the editable package, run `repotrace --help`, and pass the first smoke test. |
| 2 · Fri Dec 18 | 3 h | Implement bounded local discovery, source encoding detection, AST parsing, symbol IDs, and diagnostics. | A flat-layout fixture and a `src/` fixture produce the expected symbols and spans. Invalid, oversized, and symlinked files are reported and valid files continue to index. |
| 3 · Sat Dec 19 | 3 h | Build the module lookup, import resolver, directed graph, and `index` JSON output. | The fixture exports deterministic import edges for absolute, relative, and aliased imports. Unresolved imports and collisions have diagnostics. **Foundation milestone.** |
| 4 · Sun Dec 20 | 3 h | Add supported direct calls, evidence locations, and conservative name-binding checks. | Expected call edges match the fixture. A shadowed binding, duplicate definition, and arbitrary object method create no guessed edge. |
| 5 · Mon Dec 21 | 2 h | Implement `dependencies` and `dependents` with depth-limited BFS and source evidence. | On a cyclic fixture, both query directions return the expected nodes once, at the expected shortest distances. |
| 6 · Tue Dec 22 | 3 h | Read two Git commit snapshots, detect changed Python paths, and map line ranges to symbols in the matching snapshot. | Integration tests verify an insertion, a deleted line within a surviving function, a module-level edit, and a warning for a removed definition. Comparing commits leaves repository state untouched. |
| 7 · Wed Dec 23 | 2 h | Wire changed symbols into reverse traversal and ship text and JSON impact reports. | A two-commit fixture returns a changed leaf, a direct caller, and an indirect caller with a source-backed path. Removed symbols and skipped files have visible diagnostics. **End-to-end milestone.** |
| 8 · Thu Dec 24 | 2 h | Run fixture evaluation and one pinned public repository demonstration. Record results in `BENCHMARKS.md`. | Publish reproducible commands in the repo, exact commit(s), hardware and versions, fixture scores, timing and counts, and one manually checked evidence path. |
| 9 · Fri Dec 25 | 2 h | Write the quickstart, supported patterns, and changelog. Build a wheel and add CI for packaging and tests. | Install the wheel in a clean environment and follow the README through the fixture without repository-specific dependencies. CI or equivalent local checks pass on the Python versions declared as tested. |
| 10 · Sat Dec 26 | 2 h | Fix release blockers and rerun the release checklist. Prepare the versioned artifact and release notes. | Tests, wheel install, README commands, and the public demo pass. The `v0.1.0` release candidate is ready for distribution. |

## Technical design

### Parsing and resolution

- Use Python 3.11 grammar as the v0.1 input baseline and test the CLI on Python 3.11 and one newer runtime. `ast` gives structured definitions and source spans with no runtime dependency. Name binding and imports still require an explicit resolver. Grammar and supported dependency patterns are documented separately. [Python AST reference](https://docs.python.org/3.11/library/ast.html)
- Scan local `.py` files using the repository root or its `src/` directory as an import root. Recognize regular packages via `__init__.py`. Index modules, classes, functions, async functions, methods, and nested definitions. Resolve module names against the index before creating edges. Diagnose module-name collisions and relative imports that have no valid package anchor.
- Resolve unconditional, module-level `import pkg.mod [as alias]` and `from pkg.mod import name [as alias]`, including `from . import sibling` and `from ..pkg import name`. Emit an `IMPORTS` edge to the local module or its uniquely identified exported definition where available. Imports of a symbol also depend on its declaring module. Treat a name that could be both a submodule and a definition as ambiguous. Local scoped imports, wildcard imports, re-export chains, and namespace-package discovery are deferred.
- Resolve bare calls to uniquely bound same-module functions and directly imported functions, plus qualified calls like `alias.f()` and `pkg.mod.f()` through a known module import. Start with calls in function and method bodies. Collect bindings for the whole caller scope before resolving, including parameters and assignments. If a competing, conditional, or unsupported binding may affect the name, record a diagnostic. Skip nested lexical call resolution and treat `self.f()`, arbitrary receivers, decorators, higher-order calls, and dynamic imports as outside the supported resolver. Extracting a definition does not imply resolving calls to it.
- Give diagnostics a `path`, `line` when known, `owner_id` when available, reference name, and stable `reason` such as `external_or_missing`, `ambiguous_binding`, `unsupported_dispatch`, `syntax_error`, or `file_limit`. Keep raw source and exception snippets out of default reports.

### Graph and traversal

- Use in-memory forward and reverse adjacency maps, `dataclasses`, and a `deque`. Keep one edge per relationship and evidence location. This supports multiedges without requiring an external graph package.
- Node fields are `id`, `kind`, `qualified_name`, `path`, `start_line`, `end_line`, `parent_id`, and `is_async`. Construct IDs from repository-relative path, kind, and lexical qualified name with an unambiguous encoding such as a serialized tuple. Keep line numbers solely as evidence. Where a definition repeats under the same parent, disambiguate with a source-order ordinal, flag the binding as ambiguous, and avoid matching it across commits as a stable symbol.
- Edge fields are `source_id`, `target_id`, `kind`, `path`, `line`, `column`, and `resolution_method`. `IMPORTS` and `CALLS` point from dependent to dependency. Represent containment through `parent_id`. Preserve source evidence for each resolved edge and put unresolved references in diagnostics without synthesizing graph targets.
- For impact, seed a multi-source reverse BFS with changed head symbols. Traverse `IMPORTS` and `CALLS` only. Stop at the depth limit and use a visited set. Report distance 1 as direct and larger distances as indirect, with one reproducible shortest evidence path per result shown in original edge direction. BFS costs O(V + E) over the reachable subgraph, excluding ordering for stable output. Do not promote a function-body edit to a module-wide change, since that would overstate the affected symbols. Treat module-only results as module-level evidence.

### Git and local analysis boundaries

- Support explicit `--base` and `--head` commits for v0.1. Resolve revisions to object IDs with `git rev-parse --verify --end-of-options` and require commit objects. Use a NUL-delimited Git path-status diff to identify changes, with external diffs, text conversion, rename detection, and submodule recursion disabled. Read tracked regular-file blobs by object ID with Git plumbing. Compare decoded old and new content to obtain changed line ranges using standard-library `difflib`, skipping expensive comparisons above a documented size limit and reporting them. The head graph and changed-file analysis share input limits. [Git revision verification](https://git-scm.com/docs/git-rev-parse) · [Git diff options](https://git-scm.com/docs/git-diff)
- Map each added line against the head AST and each removed line against the base AST using the innermost definition span, including decorator lines, with the module as fallback. Reuse surviving IDs from the head graph. A removed file or definition is reported explicitly with old location and no inferred callers. A move or rename appears as removal plus addition. The working tree and pre-change caller graph are deferred. Distinguish empty impact from partial analysis caused by skipped or failed input.
- Use explicit argument vectors, no shell, controlled Git environment, no pagers, timeouts, and bounded subprocess output. For local indexing and queries, keep reads within the selected root, skip symlinks and generated or dependency directories, and use documented path exclusions. Git impact uses tracked Python blobs. Apply configurable limits for files and bytes. The analyzer performs static reads and parsing locally. Analyzed modules, hooks, filters, and third-party tests remain unexecuted.

### CLI contract

```text
repotrace index REPO [--json]
repotrace dependencies REPO SYMBOL [--depth N] [--json]
repotrace dependents REPO SYMBOL [--depth N] [--json]
repotrace impact REPO --base REV --head REV [--depth N] [--json]
```

`index --json` serves as graph export. Queries accept a graph ID or a unique qualified name and list candidates on ambiguity. Each command builds its graph for the specified input. Default depth is 3. JSON includes `schema_version`, diagnostics, and an analysis completeness flag for failed or skipped inputs. An empty successful query exits 0, invalid CLI usage exits 2, and a fatal analysis failure exits 1. Warnings and partial results remain visible in both output formats.

## Evaluation and release

- **Controlled ground truth** — Define expected symbols, edge kinds and locations, unresolved reasons, changed IDs, dependencies, and shortest paths before running the fixture. Include relative imports, aliases, an independent duplicate name, shadowing, async or nested definitions, cycles, a parse failure, a deleted line, and a removed definition. Require exact matches for the supported fixture cases and no guessed edges in the negative cases. Report import and call precision and recall separately for that defined fixture set. Compare the end-to-end result with a changed-files-only baseline.
- **Public demonstration** — Start with Requests `v2.32.5`, which uses a `src/requests` layout. Pin the exact commit IDs and select an ordinary small Python change with at least one statically supported caller. Use a clearly labeled local demo commit on the pinned version if selecting a suitable historical pair takes too long. Record indexing and query timings, counts, parse failures, unresolved references, commands, and at least one manually verified path. This is a sample, with any accuracy numbers limited to explicitly annotated fixtures or examples. Stingray is a stretch demonstration after the first one passes. [Requests source](https://github.com/psf/requests/tree/v2.32.5/src/requests) · [Requests license](https://github.com/psf/requests/blob/v2.32.5/LICENSE) · [Stingray repository](https://github.com/StingraySoftware/stingray) · [Stingray license](https://github.com/StingraySoftware/stingray/blob/main/LICENSE.rst)
- **Release checklist** — Automated tests pass, the wheel installs in a fresh environment, the README quickstart produces an evidence-backed impact report, JSON validates against the documented fields, limitations are visible, the demo and benchmarks can be reproduced, and release notes summarize supported cases. Keep scores and timings blank until measured. Public publication is separate from packaging the release candidate.
- **Scope cuts** — Defer the UI, API, AI, persistent indexing, standalone search, full Python name resolution, and runtime coverage. Optional after the release checklist is green is a static test suggestion that filters impacted nodes to top-level `test_*` functions in pytest-style filenames. It can miss fixture and runtime dependencies. Markdown reports, another real-world demo, and package registry distribution follow only if core work is complete.
- **If a milestone slips** — Narrow supported call and import forms before the Day 7 gate, with fixtures and docs updated to match. Keep one cross-module import and call pattern, commit comparison, source-backed impact paths, JSON, and the public demo. Use Day 10 for blockers before optional polish. If the release checklist still fails, report the failed gate and retain pre-release status.

At each daily checkpoint, record what passed, time spent, and the next blocker in this roadmap. Resume from the first unmet acceptance check. After approval, Day 1 starts with the package scaffold and the fixture shape that Days 2–7 will exercise.
