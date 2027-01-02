# Development setup

Use Python 3.11 or newer. Run the commands below from the repository root.

## Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\repotrace.exe --help
.\.venv\Scripts\python.exe -m pytest
```

## macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/repotrace --help
.venv/bin/python -m pytest
```

## Day 1 package and CLI

[`pyproject.toml`](pyproject.toml) builds `repotrace` from `src/repotrace/` with setuptools. It declares Python 3.11 or later and no runtime dependencies. The optional `test` extra installs pytest. [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)

The editable install registers `repotrace` through [`repotrace.cli:main`](src/repotrace/cli.py). Running the command with no arguments or with `--help` prints help. `argparse` exits with code `2` for an unknown argument. See the [v0.1 CLI contract](ROADMAP.md#cli-contract) for the full planned command set.

[`tests/test_cli.py`](tests/test_cli.py) launches the installed executable from a pytest temporary directory and checks for a successful exit, the help text, and empty standard error. This exercises both the package entry point and the CLI. [pytest integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)

## Day 2 local indexing

Use the Python API to customize scanner limits and exclusions or inspect the parsed modules directly.

```python
from repotrace.indexer import index_repository
from repotrace.scanner import ScanLimits

result = index_repository(
    "/path/to/repository",
    limits=ScanLimits(max_file_bytes=512 * 1024),
    ignore_patterns=("generated", "examples/scratch_*.py"),
)

for module in result.modules:
    for symbol in module.symbols:
        print(symbol.qualified_name, symbol.path, symbol.start_line)

for diagnostic in result.diagnostics:
    print(diagnostic.path, diagnostic.line, diagnostic.reason)
```

The defaults are 50,000 directory entries, 10,000 Python file candidates, 1 MiB per source file, and 16 MiB of source accepted for decoding per scan. File candidates are chosen in path order. A traversal that reaches the entry cap reports the directory where it stopped. Ignore patterns use case-sensitive shell-style matching over the whole repository-relative path with `/` separators. An excluded directory prunes its subtree, and the built-in directory exclusions apply at any level. Git ignore integration is outside the current scanner.

Run `python -m pytest tests/test_indexer.py` with the project virtual environment active to check both layouts, symbol IDs, spans, diagnostics, and scan limits. The file symlink test uses native symlinks when available and simulates link metadata when Windows denies that privilege. The directory link test uses a real Windows junction or a directory symlink on other platforms. See [the architecture notes](ARCHITECTURE.md) for the index data model.

## Day 3 import graph and CLI

With the project virtual environment active, run these commands from the repository root or replace `.` with the local repository path.

```sh
repotrace index .
repotrace index . --json
```

Text output reports scan counts and diagnostics. JSON schema version `1` includes `complete`, `nodes`, `edges`, and `diagnostics` alongside `schema_version`. Edge endpoints reference node IDs. Edge evidence includes the repository-relative source path, line, column, and resolution method. The CLI returns `0` for a successful report, including a partial scan, `1` when the repository path cannot be opened, and `2` for invalid CLI usage.

Run `python -m pytest tests/test_graph.py tests/test_cli.py` to verify import resolution, graph direction and evidence, deterministic JSON, and exit codes. See [import resolution and graph architecture](ARCHITECTURE.md#import-resolution-and-dependency-graph) for supported forms and diagnostic behavior.

## Day 4 call graph

`repotrace index . --json` now includes `CALLS` edges alongside `IMPORTS` edges in schema version `1`. Filter `edges` by `kind` to inspect call relationships. Each call edge points from a caller symbol to a function and includes the call site and resolution method. The text report counts both edge kinds.

Run `python -m pytest tests/test_graph.py tests/test_cli.py` to verify supported local and imported calls, exact source locations, and diagnostics for shadowed or unsupported bindings. See [direct call resolution](ARCHITECTURE.md#direct-call-resolution) for the implemented scope.

## Day 5 dependency queries

Run these examples from the RepoTrace checkout with the project virtual environment active.

```sh
repotrace dependencies . repotrace.cli.main --depth 2
repotrace dependents . repotrace.indexer.index_repository --json
```

Queries accept a unique qualified name or an exact node ID from `index --json`. On ambiguity, the CLI exits `2` and lists candidate IDs and source locations on standard error. Unknown symbols and invalid depths also exit `2`. The depth defaults to `3`. A depth of `0` returns an empty successful query.

Query JSON has `schema_version`, `complete`, `query`, `results`, and `diagnostics`. Each result includes the symbol, shortest distance, and ordered evidence edges. `dependents` shows evidence starting at the dependent, in the original edge direction. Partial scans keep the results they found and include the scan diagnostics. See [dependency traversal](ARCHITECTURE.md#dependency-traversal) for the path selection rules.

## Day 6 commit comparison

Run this from a Git repository with at least two commits and the project virtual environment active.

```python
from repotrace.changes import compare_commits

comparison = compare_commits(".", "HEAD~1", "HEAD")
for change in comparison.changed_symbols:
    print(change.symbol.qualified_name, change.base_lines, change.head_lines)
for issue in comparison.diagnostics:
    print(issue.path, issue.line, issue.reason)
```

Line ranges are one-based and inclusive. `changed_symbols` uses head identities. `removed_symbols` records old symbol spans, and `head_index` is ready for graph construction. Moved paths appear as removal and addition. `complete` reports whether the comparison could cover the requested source. See [the snapshot architecture](ARCHITECTURE.md#git-snapshots-and-changed-symbols).

Run `python -m pytest tests/test_commit_changes.py` to exercise the two-commit fixture and verify that comparison reads only committed source and preserves the checkout and staging area.

## Day 7 impact reports

Compare two commit revisions from the repository root with the project environment active.

```sh
repotrace impact . --base HEAD~1 --head HEAD
repotrace impact . --base HEAD~1 --head HEAD --depth 2 --json
```

The default depth is `3`. At depth `0`, the report still lists changes and diagnostics. JSON schema version `1` includes the resolved commit IDs, `depth`, `complete`, `changed_paths`, `changed_symbols`, `removed_symbols`, `affected_symbols`, and `diagnostics`. An affected entry carries the symbol, distance, direct or indirect classification, changed symbol ID, and ordered evidence edges. An empty complete report and a partial report both exit `0`. Invalid usage exits `2`, and a Git snapshot failure exits `1`. See [commit impact architecture](ARCHITECTURE.md#commit-impact).

Run `python -m pytest tests/test_commit_changes.py -k impact` to verify text and JSON reports against the two-commit fixtures.

## Day 8 benchmarks

Run `python benchmarks/evaluate_fixture.py` with the development environment active to regenerate the annotated fixture scores. The pinned Requests setup, exact commit IDs, measurement commands, and results are in [BENCHMARKS.md](BENCHMARKS.md).

## Day 9 wheel verification

Build the wheel and run the example using a fresh virtual environment. The README includes the commands for PowerShell and Unix shells. [Wheel installation and quickstart](README.md#build-and-install-the-wheel)

GitHub Actions builds a wheel for each Python version in the matrix, installs its `test` extra, runs the regression suite, and checks both call sites from the quickstart. Local Day 9 verification used Windows with Python 3.11.9 and 3.13.5. [CI workflow](.github/workflows/ci.yml)

## Day 10 release candidate

The candidate uses package version `0.1.0rc1`. Release verification covers a clean offline wheel install, the two-commit quickstart, JSON report fields, the automated suite, the annotated fixture, and the pinned Requests demo. [Verification results](ROADMAP.md#day-10-checkpoint) · [Release notes](CHANGELOG.md#v010rc1)

## Local impact workspace

Install the `web` extra in the development environment, then use `npm --prefix frontend ci` and `npm --prefix frontend run build` from the checkout. The build type-checks the TypeScript source and emits static files under `frontend/dist`. Use `python -m repotrace.web REPO` to serve the build and compare the selected repository at `http://127.0.0.1:8765`. Use `--frontend` to supply a different build directory or `--port` to select another loopback port.

For the browser acceptance check, create the README fixture and compare `HEAD~1` with `HEAD` at depth 3. Check `demo.leaf.compute` in Changed, `demo.service.process` at distance 1, and `demo.api.handle` at distance 2. The indirect evidence should show `demo/api.py:3:12` followed by `demo/service.py:3:12`. The API's `report` field matches `repotrace impact REPO --base HEAD~1 --head HEAD --json`. [Wheel quickstart and workspace commands](README.md#local-impact-workspace)

The workspace accepts depths from 0 through 10. Start a new service invocation to select a different repository.

### Evidence graph acceptance

Select `demo.api.handle` and confirm the graph shows `demo.api.handle → demo.service.process → demo.leaf.compute`. Use Enter on each `CALLS` edge and check the source locations against the CLI evidence. Select `demo.api` to verify the two `IMPORTS` edges as well. Use **Inspect symbol** on the intermediate node to open its one-edge path, then use it on the changed leaf to open the changed-line view.

### Nearby dependency acceptance

In the graph for `demo.api.handle`, select the intermediate node `demo.service.process` and expand its nearby dependencies. The outgoing branch shows `demo.leaf.compute` at `demo/service.py:3:12`. The incoming branch shows `demo.api.handle` at `demo/api.py:3:12`. Open each row to inspect its evidence.

With the fixture checked out at the comparison's head, these CLI queries return the matching one-hop results.

```sh
repotrace dependencies .venv-wheel/impact-demo demo.service.process --depth 1 --json
repotrace dependents .venv-wheel/impact-demo demo.service.process --depth 1 --json
```

The workspace keeps each expansion pinned to the reported head commit. Working-tree edits can change what the standalone CLI queries see.
