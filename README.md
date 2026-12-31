# RepoTrace

RepoTrace is a local CLI for understanding dependencies and potential change impact in Python repositories. It extracts symbols and supported import and call relationships through static analysis. Impact reports show a shortest dependency path from each affected symbol to a changed symbol, with a source location for every edge.

## Build and install the wheel

Use Python 3.11 or newer and Git. From the RepoTrace checkout, build the wheel and install it into a new virtual environment.

```sh
python -m pip wheel --no-deps --wheel-dir dist .
python -m venv .venv-wheel
```

Activate the environment with one of these commands.

| Shell | Activation command |
| --- | --- |
| PowerShell | `.\.venv-wheel\Scripts\Activate.ps1` |
| macOS or Linux | `source .venv-wheel/bin/activate` |

```sh
python -m pip install --no-index dist/repotrace-0.1.0.dev0-py3-none-any.whl
repotrace --help
```

The wheel includes the `repotrace` command and has no runtime Python dependencies. Building from source may download build dependencies.

## Quickstart

With the wheel environment active, create a sample Git repository with two commits and compare them.

```sh
python examples/create_impact_demo.py .venv-wheel/impact-demo
repotrace impact .venv-wheel/impact-demo --base HEAD~1 --head HEAD
repotrace impact .venv-wheel/impact-demo --base HEAD~1 --head HEAD --json
```

The fixture changes `demo.leaf.compute`. The report includes `demo.service.process` at distance 1 and `demo.api.handle` at distance 2. The indirect caller's evidence follows these two call sites.

```text
demo.api.handle --CALLS--> demo.service.process [demo/api.py:3:12]
demo.service.process --CALLS--> demo.leaf.compute [demo/service.py:3:12]
```

The report also includes module-level dependents through imports. For another fixture run, pass a new directory to the example script.

## Commands

```text
repotrace index REPO [--json]
repotrace dependencies REPO SYMBOL [--depth N] [--json]
repotrace dependents REPO SYMBOL [--depth N] [--json]
repotrace impact REPO --base REV --head REV [--depth N] [--json]
```

Queries accept a unique qualified symbol name or a graph ID from `index --json`. The default depth is 3. Impact analysis uses committed Python source and the head dependency graph. See [supported patterns and limits](SUPPORTED_PATTERNS.md), [development setup](DEVELOPMENT.md), and [measured benchmarks](BENCHMARKS.md).
