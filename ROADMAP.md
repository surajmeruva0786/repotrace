# RepoTrace v0.1 ten-day delivery plan

**Status** — Approved on December 19, 2026. Days 1–10 passed. The first v0.1.0 release candidate is `0.1.0rc1`.

**Schedule** — December 19–28, 2026, inclusive, in India Standard Time. Each row is due by the end of its listed date. The plan allocates 24 focused hours across the ten days. Days 1–3 are the eight-hour foundation milestone.

**Day 10 outcome** — A cleanly installable Python CLI that can answer “What may depend on the Python code changed between these two commits, and what source evidence supports that?” A user can reproduce the answer on an included fixture and inspect a separate, measured example from a public repository.

See [development setup](DEVELOPMENT.md) for editable installation and smoke-test commands.

## Daily deadlines

| Day and deadline (IST) | Time | Build | Acceptance check |
| --- | ---: | --- | --- |
| 1 · Sat Dec 19 | 2 h | Confirm the supported patterns and CLI below. Set up Python 3.11+, packaging, `argparse`, pytest, and a tiny Git fixture design. | In a fresh virtual environment, install the editable package, run `repotrace --help`, and pass the first smoke test. |
| 2 · Sun Dec 20 | 3 h | Implement bounded local discovery, source encoding detection, AST parsing, symbol IDs, and diagnostics. | A flat-layout fixture and a `src/` fixture produce the expected symbols and spans. Invalid, oversized, and symlinked files are reported and valid files continue to index. |
| 3 · Mon Dec 21 | 3 h | Build the module lookup, import resolver, directed graph, and `index` JSON output. | The fixture exports deterministic import edges for absolute, relative, and aliased imports. Unresolved imports and collisions have diagnostics. **Foundation milestone.** |
| 4 · Tue Dec 22 | 3 h | Add supported direct calls, evidence locations, and conservative name-binding checks. | Expected call edges match the fixture. A shadowed binding, duplicate definition, and arbitrary object method create no guessed edge. |
| 5 · Wed Dec 23 | 2 h | Implement `dependencies` and `dependents` with depth-limited BFS and source evidence. | On a cyclic fixture, both query directions return the expected nodes once, at the expected shortest distances. |
| 6 · Thu Dec 24 | 3 h | Read two Git commit snapshots, detect changed Python paths, and map line ranges to symbols in the matching snapshot. | Integration tests verify an insertion, a deleted line within a surviving function, a module-level edit, and a warning for a removed definition. Comparing commits leaves repository state untouched. |
| 7 · Fri Dec 25 | 2 h | Wire changed symbols into reverse traversal and ship text and JSON impact reports. | A two-commit fixture returns a changed leaf, a direct caller, and an indirect caller with a source-backed path. Removed symbols and skipped files have visible diagnostics. **End-to-end milestone.** |
| 8 · Sat Dec 26 | 2 h | Run fixture evaluation and one pinned public repository demonstration. Record results in `BENCHMARKS.md`. | Publish reproducible commands in the repo, exact commit(s), hardware and versions, fixture scores, timing and counts, and one manually checked evidence path. |
| 9 · Sun Dec 27 | 2 h | Write the quickstart, supported patterns, and changelog. Build a wheel and add CI for packaging and tests. | Install the wheel in a clean environment and follow the README through the fixture without repository-specific dependencies. CI or equivalent local checks pass on the Python versions declared as tested. |
| 10 · Mon Dec 28 | 2 h | Fix release blockers and rerun the release checklist. Prepare the versioned artifact and release notes. | Tests, wheel install, README commands, and the public demo pass. The `v0.1.0` release candidate is ready for distribution. |

## Daily checkpoints

### Day 1 checkpoint

- **Completed on December 19, 2026 IST.** Added the `src/repotrace/` package, the setuptools configuration and `test` extra in [`pyproject.toml`](pyproject.toml), the `argparse` entry point, and a smoke test for the installed command. Confirmed the v0.1 Python 3.11 baseline and [CLI contract](#cli-contract).
- **Verified.** Editable installation passed in a fresh Windows virtual environment with Python 3.11.9. `repotrace --help` exited `0`, an unknown option exited `2`, pytest 9.2.0 reported `1 passed`, and `pip check` reported no broken requirements. The checkpoint took about five minutes.
- **Ready for Day 2.** The [two-commit fixture design](#two-commit-fixture-design) specifies cases and expected outcomes for later tests. Start with bounded local discovery, encoding detection, AST extraction, symbol IDs, and diagnostics. There are no open blockers.

### Day 2 checkpoint

- **Completed on December 19, 2026 IST.** Implemented bounded local discovery, source decoding, AST extraction, qualified symbols with stable IDs, and diagnostics. The [indexing API](DEVELOPMENT.md#day-2-local-indexing) exposes scan limits and exclusions. The [architecture notes](ARCHITECTURE.md) record the file-reading and symbol identity rules.
- **Verified.** Both fixture layouts produced the expected module names, symbols, and spans. Invalid, oversized, and linked inputs produced diagnostics while valid files continued to index. On Windows with Python 3.11.9 and pytest 9.2.0, all nine tests passed, including a real directory junction and simulated file symlink metadata. The account lacked permission to create a native file symlink. Implementation and acceptance checks took about eight minutes.
- **Ready for Day 3.** Build the module lookup, import resolver, and directed graph from the parsed modules, then expose them with `index --json`. There are no open blockers.

### Day 3 checkpoint

- **Completed on December 20, 2026 IST.** Built the module lookup, import resolver, directed graph, and `repotrace index` in text and JSON modes. The graph preserves source locations and keeps both forward and reverse adjacency.
- **Verified.** Flat and `src/` fixtures produced the expected edges and evidence for absolute, relative, and aliased imports. Collisions and unresolved imports produced diagnostics. Repeated installed CLI runs yielded identical JSON. All 14 tests passed on Windows with Python 3.11.9 and pytest 9.2.0, including the existing junction regression. Implementation and verification took about five minutes.
- **Ready for Day 4.** Add source-backed direct call edges and conservative name-binding checks. There are no open blockers.

### Day 4 checkpoint

- **Completed on December 22, 2026 IST.** Added `CALLS` edges for same-module functions, direct import aliases, and qualified module imports. Call edges carry the owning symbol and call-site evidence. Text reports count both edge kinds, and JSON uses the existing schema.
- **Verified.** Exact call edges and locations matched the fixture, including async functions and method bodies. Shadowed names, duplicate definitions, competing attribute writes, and arbitrary receivers produced diagnostics. The installed CLI serialized both edge kinds. All 16 tests passed on Windows with Python 3.11.9 and pytest 9.2.0. Implementation and verification took about five minutes.
- **Ready for Day 5.** Add depth-limited forward and reverse traversals and evidence paths for `dependencies` and `dependents`. There are no open blockers.

### Day 5 checkpoint

- **Completed on December 22, 2026 IST.** Added `dependencies` and `dependents` in text and JSON with depth-limited breadth-first traversal. The commands accept graph IDs or unique qualified names and report one shortest source-evidence path per result.
- **Verified.** The cyclic fixture returned each expected result once and at the shortest distance in both directions. Tests checked depth limits, deterministic path selection, original edge direction in reverse evidence, ambiguous selectors, and partial scan diagnostics. All 18 tests passed on Windows with Python 3.11.9 and pytest 9.2.0. Implementation and verification took about three minutes.
- **Ready for Day 6.** Read base and head Git snapshots and map changed Python lines to symbols. There are no open blockers.

### Day 6 checkpoint

- **Completed on December 24, 2026 IST.** Added bounded Git snapshot reads and changed-symbol mapping. The comparison returns resolved commit IDs, changed paths, line ranges from each snapshot, removal diagnostics, and the parsed head index.
- **Verified.** Tests covered a head insertion, a deleted line in a surviving function, a module-level edit, a removed definition, and decorator evidence for a nested function. The fixture preserved HEAD, staging, and dirty working files. All 22 tests passed on Windows with Python 3.11.9. Implementation and verification took about six minutes.
- **Ready for Day 7.** Connect changed head symbols to reverse traversal and add the text and JSON impact command. There are no open blockers.

### Day 7 checkpoint

- **Completed on December 24, 2026 IST.** Added `repotrace impact` in text and JSON. It builds the graph from the head commit and reports the shortest source-backed path from each affected symbol to a changed symbol.
- **Verified.** The two-commit fixture showed a changed leaf, direct and indirect callers, exact call-site locations, a removed definition, and a skipped oversized source. Tests verified nearest-seed selection, depth limits, byte-identical JSON, and complete empty results. All 25 tests passed on Windows with Python 3.11.9. Implementation and verification took about three minutes.
- **Ready for Day 8.** Evaluate fixture accuracy and run a pinned Requests demonstration. Record the methodology and results in `BENCHMARKS.md`. There are no open blockers.

### Day 8 checkpoint

- **Completed on December 31, 2026 IST.** Added the annotated fixture evaluation and ran the installed CLI on a reproducible local commit based on Requests `v2.32.5`. [Benchmark methods and commands](BENCHMARKS.md)
- **Verified.** The fixture matched all seven import edges, two call edges, and four affected symbols. The Requests run found 23 potential dependents. The `get → request` call was verified against the demo head. All 25 regression tests passed.
- **Ready for Day 9.** Write the quickstart, supported patterns, and changelog. Add CI and verify a clean wheel install.

### Day 9 checkpoint

- **Completed on December 31, 2026 IST.** Added the wheel quickstart, two-commit example, supported-patterns guide, changelog, and GitHub Actions checks for Python 3.11 and 3.13. [Quickstart](README.md) · [Supported patterns](SUPPORTED_PATTERNS.md) · [Changelog](CHANGELOG.md)
- **Verified.** Built `repotrace-0.1.0.dev0-py3-none-any.whl` and installed it offline into a fresh Python 3.11.9 environment. The README example reported the changed leaf and both caller distances with exact evidence in text and JSON. All 25 regression tests passed on Windows on Python 3.11.9 and on Python 3.13.5 with the wheel installed. Both GitHub Actions jobs passed on Ubuntu. [CI run](https://github.com/surajmeruva0786/repotrace/actions/runs/52962308182)
- **Ready for Day 10.** Rerun the release checklist and pinned demo, resolve any blockers, and prepare the versioned release candidate and release notes.

### Day 10 checkpoint

- **Completed on December 31, 2026 IST.** Prepared the `0.1.0rc1` wheel and release notes. The wheel is built from `pyproject.toml` and the README installs the exact candidate version. [Release notes](CHANGELOG.md#v010rc1) · [Wheel quickstart](README.md#build-and-install-the-wheel)
- **Verified.** A fresh Python 3.11.9 environment installed the wheel offline and reproduced the quickstart. All four CLI JSON commands matched their documented version 1 fields. The Windows regression suite passed all 25 tests with the candidate installed on Python 3.13.5.
- **Reproduced.** The fixture matched the seven import edges, two call edges, and four affected symbols. The pinned Requests demo reported 23 potential dependents, including the verified `get → request` call. [Benchmark reproduction](BENCHMARKS.md)

## Technical design

### Post-v0.1 local workspace

- **Commit comparison and evidence view complete.** The React workspace compares two commits through an optional loopback FastAPI service and displays searchable changed and affected symbols with source evidence.
- **Verified.** The browser API report matched the CLI quickstart JSON. Edge reproduced the changed leaf, both caller distances, and exact call sites. Filtering, invalid revisions, and the mobile layout passed. The production frontend built successfully and all 25 Python regression tests passed. [Workspace quickstart](README.md#local-impact-workspace)
- **Focused evidence graph complete.** The selected result shows a directed path with interactive symbol nodes and `CALLS` or `IMPORTS` edges. The corresponding result or changed lines can be opened from the path.
- **Graph verified.** Every quickstart path matched CLI node order, edge direction and type, and exact source locations. The production build and Edge checks passed for keyboard selection, symbol navigation, the existing comparison workflow, and mobile layout. [Graph acceptance steps](DEVELOPMENT.md#evidence-graph-acceptance)
- **Nearby dependency expansion complete.** A selected graph node can show its incoming and outgoing neighbors with one-hop evidence from the comparison's head commit.
- **Expansion verified.** Edge matched both CLI depth-1 queries for all three nodes on the quickstart call path. The test edited the checkout and confirmed the workspace still used the committed source. The frontend build and all 25 Python tests passed. [Expansion acceptance steps](DEVELOPMENT.md#nearby-dependency-acceptance)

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

## Two-commit fixture design

Create the commits in a temporary Git repository with test-local identity. Use `demo/` with `__init__.py` for the flat layout and reuse the same Python files under `src/demo/` for the `src/` layout. Compare the resulting symbol names and source spans, with repository-relative paths and IDs reflecting each layout. Keep the expected graph and source locations as hand-written test data.

| File under `demo/` | Base contents | Head change and expected result |
| --- | --- | --- |
| `leaf.py` | `compute()` has an unused local assignment followed by a return. | Delete the assignment. The old line maps to the surviving `demo.leaf.compute` ID. |
| `service.py` | `from .leaf import compute as run`. `process()` returns `run()`. | The call at `return run()` makes `demo.service.process` a direct dependent of `compute`. |
| `api.py` | `import demo.service as service`. `handle()` returns `service.process()`. | The call at `return service.process()` gives `demo.api.handle` a distance of two from `compute`, with both call sites in the evidence path. |
| `settings.py` | A module-level `MODE` assignment. | Edit the assignment. The changed ID is `demo.settings`. |
| `extras.py` | An async function with a nested definition, followed by `obsolete()`. | Insert a line in the async function and remove `obsolete()`. Expect the surviving async ID and a removal diagnostic with the old span. |

Add small, isolated variants for negative and boundary checks. A parameter named `run` shadows the imported alias, two same-scope definitions make the binding ambiguous, and `obj.compute()` exercises unsupported dispatch. A separate module defining `compute()` verifies that identical simple names stay independent. Two modules importing each other exercise cycle handling. An invalid Python file checks that valid files still index. Keep these variants out of the main caller chain so its expected distances can be checked directly.

## Evaluation and release

- **Controlled ground truth** — Define expected symbols, edge kinds and locations, unresolved reasons, changed IDs, dependencies, and shortest paths before running the fixture. Include relative imports, aliases, an independent duplicate name, shadowing, async or nested definitions, cycles, a parse failure, a deleted line, and a removed definition. Require exact matches for the supported fixture cases and no guessed edges in the negative cases. Report import and call precision and recall separately for that defined fixture set. Compare the end-to-end result with a changed-files-only baseline.
- **Public demonstration** — Start with Requests `v2.32.5`, which uses a `src/requests` layout. Pin the exact commit IDs and select an ordinary small Python change with at least one statically supported caller. Use a clearly labeled local demo commit on the pinned version if selecting a suitable historical pair takes too long. Record indexing and query timings, counts, parse failures, unresolved references, commands, and at least one manually verified path. This is a sample, with any accuracy numbers limited to explicitly annotated fixtures or examples. Stingray is a stretch demonstration after the first one passes. [Requests source](https://github.com/psf/requests/tree/v2.32.5/src/requests) · [Requests license](https://github.com/psf/requests/blob/v2.32.5/LICENSE) · [Stingray repository](https://github.com/StingraySoftware/stingray) · [Stingray license](https://github.com/StingraySoftware/stingray/blob/main/LICENSE.rst)
- **Release checklist** — Automated tests pass, the wheel installs in a fresh environment, the README quickstart produces an evidence-backed impact report, JSON validates against the documented fields, limitations are visible, the demo and benchmarks can be reproduced, and release notes summarize supported cases. Keep scores and timings blank until measured. Public publication is separate from packaging the release candidate.
- **Scope cuts** — Defer the UI, API, AI, persistent indexing, standalone search, full Python name resolution, and runtime coverage. Optional after the release checklist is green is a static test suggestion that filters impacted nodes to top-level `test_*` functions in pytest-style filenames. It can miss fixture and runtime dependencies. Markdown reports, another real-world demo, and package registry distribution follow only if core work is complete.
- **If a milestone slips** — Narrow supported call and import forms before the Day 7 gate, with fixtures and docs updated to match. Keep one cross-module import and call pattern, commit comparison, source-backed impact paths, JSON, and the public demo. Use Day 10 for blockers before optional polish. If the release checklist still fails, report the failed gate and retain pre-release status.

At each daily checkpoint, record what passed, time spent, and the next blocker in this roadmap. Resume from the first unmet acceptance check.
