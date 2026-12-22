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

    query = run_cli(tmp_path, "dependents", ".", "leaf.compute", "--depth", "1", "--json")
    assert query.returncode == 0 and query.stderr == ""
    query_report = json.loads(query.stdout)
    assert query_report["complete"] is False
    assert query_report["diagnostics"] == report["diagnostics"]
    assert [(row["symbol"]["qualified_name"], row["evidence"][0]["kind"])
            for row in query_report["results"]] == [("app", "IMPORTS"), ("app.caller", "CALLS")]


def test_installed_index_exit_codes(tmp_path):
    empty = run_cli(tmp_path, "index", ".", "--json")
    assert empty.returncode == 0 and json.loads(empty.stdout)["edges"] == []

    invalid = run_cli(tmp_path, "index")
    assert invalid.returncode == 2

    missing = run_cli(tmp_path, "index", "missing-directory", "--json")
    assert missing.returncode == 1 and missing.stdout == ""
    assert "could not open the repository directory" in missing.stderr


def test_dependency_queries_on_a_cycle_return_shortest_evidence_once(tmp_path):
    modules = {
        "a": "import b\nimport c\nimport b as again\n",
        "b": "import d\n",
        "c": "import a\nimport d\n",
        "d": "import e\n",
        "e": "import b\n",
    }
    for name, source in modules.items():
        (tmp_path / f"{name}.py").write_text(source, encoding="utf-8")

    forward_args = ("dependencies", ".", "a", "--json")
    forward = run_cli(tmp_path, *forward_args)
    reverse = run_cli(tmp_path, "dependents", ".", "d", "--depth", "2", "--json")
    limited = run_cli(tmp_path, *forward_args, "--depth", "1")
    assert forward.returncode == reverse.returncode == limited.returncode == 0
    assert forward.stdout == run_cli(tmp_path, *forward_args).stdout
    forward_report, reverse_report, limited_report = map(
        json.loads, (forward.stdout, reverse.stdout, limited.stdout)
    )
    assert forward_report["schema_version"] == 1 and forward_report["complete"] is True
    assert forward_report["query"]["depth"] == 3
    assert reverse_report["query"]["command"] == "dependents"

    def results(report):
        return [(row["symbol"]["qualified_name"], row["distance"]) for row in report["results"]]

    assert results(forward_report) == [("b", 1), ("c", 1), ("d", 2), ("e", 3)]
    assert results(reverse_report) == [("b", 1), ("c", 1), ("a", 2), ("e", 2)]
    assert results(limited_report) == [("b", 1), ("c", 1)]

    a = forward_report["query"]["symbol"]["id"]
    b = forward_report["results"][0]["symbol"]["id"]
    d = reverse_report["query"]["symbol"]["id"]
    forward_path = forward_report["results"][2]["evidence"]
    reverse_path = reverse_report["results"][2]["evidence"]
    assert forward_path == reverse_path
    assert [(edge["source_id"], edge["target_id"], edge["path"], edge["line"], edge["column"])
            for edge in reverse_path] == [(a, b, "a.py", 1, 8), (b, d, "b.py", 1, 8)]

    text = run_cli(tmp_path, "dependents", ".", d, "--depth", "2")
    assert text.returncode == 0
    assert "2  a (a.py:1)" in text.stdout
    assert "a --IMPORTS--> b [a.py:1:8]" in text.stdout


def test_query_selectors_and_empty_results(tmp_path):
    (tmp_path / "source.py").write_text("def work():\n    pass\ndef work():\n    pass\n", encoding="utf-8")
    report = json.loads(run_cli(tmp_path, "index", ".", "--json").stdout)
    candidates = [node for node in report["nodes"] if node["qualified_name"] == "source.work"]

    ambiguous = run_cli(tmp_path, "dependencies", ".", "source.work", "--json")
    assert ambiguous.returncode == 2 and ambiguous.stdout == ""
    assert "ambiguous symbol" in ambiguous.stderr
    for node in candidates:
        assert node["id"] in ambiguous.stderr

    exact = run_cli(tmp_path, "dependencies", ".", candidates[0]["id"], "--depth", "0", "--json")
    assert exact.returncode == 0
    exact_report = json.loads(exact.stdout)
    assert exact_report["query"]["symbol"]["id"] == candidates[0]["id"]
    assert exact_report["query"]["depth"] == 0
    assert exact_report["results"] == []

    unknown = run_cli(tmp_path, "dependents", ".", "work")
    assert unknown.returncode == 2 and "unknown symbol" in unknown.stderr
    invalid = run_cli(tmp_path, "dependencies", ".", "source", "--depth", "-1")
    assert invalid.returncode == 2 and "depth must be a nonnegative integer" in invalid.stderr
