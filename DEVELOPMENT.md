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

The editable install makes source changes immediately available and registers the `repotrace` command. The `test` extra installs pytest. The smoke test runs the installed command from outside the source checkout. [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) · [pytest integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)
