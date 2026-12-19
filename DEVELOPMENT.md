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

[`pyproject.toml`](pyproject.toml) builds `repotrace` from `src/repotrace/` with setuptools. It declares Python 3.11 or later, the development version `0.1.0.dev0`, and no runtime dependencies. The optional `test` extra installs pytest. [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)

The editable install registers `repotrace` through [`repotrace.cli:main`](src/repotrace/cli.py). Running the command with no arguments or with `--help` prints help. `argparse` exits with code `2` for an unknown argument. The analysis subcommands are specified in the [v0.1 CLI contract](ROADMAP.md#cli-contract) and will be added as the engine milestones land.

[`tests/test_cli.py`](tests/test_cli.py) launches the installed executable from a pytest temporary directory and checks for a successful exit, the help text, and empty standard error. This exercises both the package entry point and the CLI. [pytest integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)

## Day 2 local indexing

Use the Python API to exercise the scanner and parser while the `index` command is being built.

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
