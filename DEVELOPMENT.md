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
