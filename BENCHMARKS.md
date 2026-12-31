# RepoTrace v0.1 benchmarks

Measured on December 31, 2026 IST using the Day 7 analyzer at `c887c5a` (`0.1.0.dev0`), Python 3.11.9, and Git 2.51.1.windows.1. The host ran Windows 11 25H2 build 26200 with an Intel Xeon W-2133 at 3.60 GHz and 12 logical processors.

## Controlled two-commit fixture

Run with Git and the RepoTrace development environment active.

```sh
python benchmarks/evaluate_fixture.py
```

The script creates base `19666fae247135a9bd337e559fe6f640b69672ba` and head `7ef81e31c14578a526c4febac39714f2ba7e3675` in a temporary repository. Its hand-written expectations cover 15 head symbols, absolute and relative imports, aliases, cyclic imports, a duplicate simple name in a different module, a shadowed parameter, an async definition with a nested function, and a syntax error. The change mapper must assign the base-side deletion to the surviving leaf and report the removed definition with its old location. See the [fixture and expected results](benchmarks/evaluate_fixture.py).

An edge matches when its kind, endpoints, and source path, line, and column match the expected record. The impact check also asserts exact paths and distances. The intentionally invalid source causes a partial report, as expected. The scores cover these annotated cases.

| Evaluated result | True positives | False positives | False negatives | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Import edges | 7 | 0 | 0 | 100% | 100% |
| Call edges | 2 | 0 | 0 | 100% | 100% |
| Affected symbols | 4 | 0 | 0 | 100% | 100% |

The changed-files-only baseline flags `demo/leaf.py` and `demo/extras.py`. Both caller functions and both module dependents live outside those files, so the baseline covers 0 of 4 expected dependents. Reverse traversal finds all four. The indirect function path is `demo.api.handle → demo.service.process → demo.leaf.compute`.

## Pinned Requests demonstration

The base is the Requests `v2.32.5` commit `b25c87d7cb8d6a18a37fa12442b5f883f9e41741`. The demo head `0337762cbd78ffe4717dd1ce3487a6dca3e52467` is a reproducible local commit that adds a comment inside `requests.api.request`. It represents a controlled source edit with known callers. [Upstream release](https://github.com/psf/requests/releases/tag/v2.32.5) · [Apache 2.0 license](https://github.com/psf/requests/blob/v2.32.5/LICENSE)

From the RepoTrace checkout in PowerShell with the development environment active, start with a fresh destination.

```powershell
$demo = '.venv/requests-day8'
git -c core.autocrlf=false clone --depth 1 --branch v2.32.5 https://github.com/psf/requests.git $demo
$demoHead = python benchmarks/prepare_requests_demo.py $demo
python benchmarks/measure_requests.py $demo $demoHead
repotrace impact $demo --base b25c87d7cb8d6a18a37fa12442b5f883f9e41741 --head $demoHead
```

Each timing uses one warm-up and five measured subprocess runs on the demo checkout. Wall-clock time includes process startup, analysis, and JSON serialization. The `dependents` command rebuilds the index on each run. The runner checks byte-identical JSON across runs.

| Command | Median | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| `index --json` | 781.2 ms | 731.1 ms | 1,117.6 ms |
| `dependents requests.api.request --json` | 668.1 ms | 636.6 ms | 764.7 ms |
| `impact --json` | 1,127.3 ms | 1,062.9 ms | 1,196.3 ms |

The index parsed 36 Python files with zero parse failures and reported 791 symbols, 449 import edges, and 193 call edges. Its 2,413 diagnostics comprised one expected path exclusion and the following unresolved relationships.

| Diagnostic | Count |
| --- | ---: |
| `external_or_missing` | 542 |
| `unsupported_import_scope` | 37 |
| `unsupported_dispatch` | 1,122 |
| `ambiguous_binding` | 22 |
| `unsupported_binding` | 689 |

The impact report identified one changed path, one changed symbol, eight direct dependents, and 15 indirect dependents at depth 3. Manual inspection of the demo head confirmed that `requests.api.get` calls `requests.api.request` at `src/requests/api.py:74:12`. The new comment is at line 15, inside the target definition. The upstream call is one line earlier. [Pinned upstream call site](https://github.com/psf/requests/blob/b25c87d7cb8d6a18a37fa12442b5f883f9e41741/src/requests/api.py#L73)

The demo measures runtime, graph size, and one verified path on Requests. Fixture scores apply to the annotated fixture.
