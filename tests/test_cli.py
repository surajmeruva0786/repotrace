import json
import os
import subprocess
import sysconfig
from pathlib import Path


def run_cli(directory, *args):
    executable_name = "repotrace.exe" if os.name == "nt" else "repotrace"
    executable = Path(sysconfig.get_path("scripts")) / executable_name

    return subprocess.run(
        [str(executable), *args],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=10,
    )


def test_installed_cli_shows_help(tmp_path):
    result = run_cli(tmp_path, "--help")

    assert result.returncode == 0
    assert "usage: repotrace" in result.stdout
    assert "change impact in Python repositories" in result.stdout
    assert result.stderr == ""


def test_installed_index_exports_deterministic_partial_graph(tmp_path):
    (tmp_path / "leaf.py").write_text("def compute():\n    pass\n", encoding="utf-8")
    (tmp_path / "app.py").write_text(
        "from leaf import compute as run\ndef caller():\n    run()\n", encoding="utf-8"
    )
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")

    result = run_cli(tmp_path, "index", ".", "--json")
    report = json.loads(result.stdout)

    assert result.returncode == 0 and result.stderr == ""
    assert run_cli(tmp_path, "index", ".", "--json").stdout == result.stdout
    assert report["schema_version"] == 1
    assert report["complete"] is False
    names = {node["id"]: node["qualified_name"] for node in report["nodes"]}
    assert {
        (edge["kind"], names[edge["source_id"]], names[edge["target_id"]]) for edge in report["edges"]
    } == {
        ("IMPORTS", "app", "leaf"), ("IMPORTS", "app", "leaf.compute"),
        ("CALLS", "app.caller", "leaf.compute"),
    }
    assert [(item["path"], item["reason"]) for item in report["diagnostics"]] == [
        ("broken.py", "syntax_error"),
    ]
    text = run_cli(tmp_path, "index", ".")
    assert text.returncode == 0 and "(partial)" in text.stdout
    assert "IMPORTS=2, CALLS=1" in text.stdout
    assert "broken.py:1: syntax_error" in text.stdout


def test_installed_index_exit_codes(tmp_path):
    empty = run_cli(tmp_path, "index", ".", "--json")
    assert empty.returncode == 0 and json.loads(empty.stdout)["edges"] == []

    invalid = run_cli(tmp_path, "index")
    assert invalid.returncode == 2

    missing = run_cli(tmp_path, "index", "missing-directory", "--json")
    assert missing.returncode == 1 and missing.stdout == ""
    assert "could not open the repository directory" in missing.stderr
