"""Evaluate a hand-annotated two-commit repository against RepoTrace."""

import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from repotrace.changes import compare_commits
from repotrace.impact import build_impact

SOURCES = {
    "demo/__init__.py": "",
    "demo/leaf.py": "def compute():\n    unused = 0\n    return 1\n",
    "demo/service.py": (
        "from .leaf import compute as run\n"
        "def process():\n    return run()\n"
        "def shadow(run):\n    return run()\n"
    ),
    "demo/api.py": "import demo.service as service\ndef handle():\n    return service.process()\n",
    "demo/other.py": "def compute():\n    return 2\n",
    "demo/a.py": "from . import b\n",
    "demo/b.py": "from . import a\n",
    "demo/extras.py": (
        "async def task():\n    def inner():\n        return 3\n    return 1\n\n"
        "def obsolete():\n    return 0\n"
    ),
    "bad.py": "def broken(:\n",
}
HEAD_EDITS = {
    "demo/leaf.py": "def compute():\n    return 1\n",
    "demo/extras.py": "async def task():\n    def inner():\n        return 3\n    return 1\n\n",
}
EXPECTED_NODES = {
    "demo", "demo.a", "demo.b", "demo.api", "demo.api.handle", "demo.extras",
    "demo.extras.task", "demo.extras.task.inner", "demo.leaf", "demo.leaf.compute",
    "demo.other", "demo.other.compute", "demo.service", "demo.service.process", "demo.service.shadow",
}
EXPECTED_IMPORTS = {
    ("demo.a", "demo", "demo/a.py", 1, 15),
    ("demo.a", "demo.b", "demo/a.py", 1, 15),
    ("demo.b", "demo", "demo/b.py", 1, 15),
    ("demo.b", "demo.a", "demo/b.py", 1, 15),
    ("demo.api", "demo.service", "demo/api.py", 1, 8),
    ("demo.service", "demo.leaf", "demo/service.py", 1, 19),
    ("demo.service", "demo.leaf.compute", "demo/service.py", 1, 19),
}
EXPECTED_CALLS = {
    ("demo.api.handle", "demo.service.process", "demo/api.py", 3, 12),
    ("demo.service.process", "demo.leaf.compute", "demo/service.py", 3, 12),
}
EXPECTED_IMPACT = {
    "demo.service": (1, ["IMPORTS"], ["demo.service", "demo.leaf.compute"]),
    "demo.service.process": (1, ["CALLS"], ["demo.service.process", "demo.leaf.compute"]),
    "demo.api": (2, ["IMPORTS", "IMPORTS"], ["demo.api", "demo.service", "demo.leaf.compute"]),
    "demo.api.handle": (2, ["CALLS", "CALLS"], ["demo.api.handle", "demo.service.process", "demo.leaf.compute"]),
}


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "user.name=RepoTrace Fixture", "-c", "user.email=fixture@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", f"core.hooksPath={os.devnull}",
         "-C", str(repo), *args],
        env={**os.environ, "GIT_AUTHOR_DATE": "2026-12-26T00:00:00Z",
             "GIT_COMMITTER_DATE": "2026-12-26T00:00:00Z"},
        timeout=30,
    )


def snapshot(repo, sources, message):
    for filename, source in sources.items():
        path = repo / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode("utf-8"))
    git(repo, "add", "--all")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD").decode().strip()


def score(expected, actual):
    tp = len(expected & actual)
    return {
        "tp": tp, "fp": len(actual - expected), "fn": len(expected - actual),
        "precision": tp / len(actual) if actual else None,
        "recall": tp / len(expected),
    }


def evaluate(repo):
    git(repo, "init", "-q", "--object-format=sha1")
    base = snapshot(repo, SOURCES, "Fixture base")
    head = snapshot(repo, HEAD_EDITS, "Fixture head")
    changes = compare_commits(repo, base, head)
    impact = build_impact(changes)
    graph = impact.graph
    names = {node.id: node.qualified_name for node in graph.nodes.values()}
    predicted = {"IMPORTS": set(), "CALLS": set()}
    for edge in graph.edges:
        predicted[edge.kind].add((
            names[edge.source_id], names[edge.target_id], edge.path, edge.line, edge.column,
        ))
    impact_paths = {
        names[match.node_id]: (
            match.distance, [edge.kind for edge in match.evidence],
            [names[edge.source_id] for edge in match.evidence] + [names[match.evidence[-1].target_id]],
        )
        for match in impact.affected
    }
    expected_affected = set(EXPECTED_IMPACT)
    changed_paths = {path.path for path in changes.paths}
    changed_file_baseline = {
        name for name in expected_affected
        if any(node.qualified_name == name and node.path in changed_paths for node in graph.nodes.values())
    }
    actual_diagnostics = {
        (item.path, item.reason, item.line, item.reference) for item in impact.diagnostics
    }
    assert actual_diagnostics == {
        ("bad.py", "syntax_error", 1, None),
        ("demo/extras.py", "removed_symbol", 6, "demo.extras.obsolete"),
        ("demo/service.py", "ambiguous_binding", 5, "run"),
    }, actual_diagnostics
    assert set(names.values()) == EXPECTED_NODES
    (change,) = changes.changed_symbols
    assert change.symbol.id == '["demo/leaf.py","function","demo.leaf.compute"]'
    assert [(span.start_line, span.end_line) for span in change.base_lines] == [(2, 2)]
    assert change.head_lines == ()
    assert impact_paths == EXPECTED_IMPACT, impact_paths
    assert not impact.complete
    for kind, expected in (("IMPORTS", EXPECTED_IMPORTS), ("CALLS", EXPECTED_CALLS)):
        assert predicted[kind] == expected, (kind, predicted[kind] - expected, expected - predicted[kind])
    return {
        "base": base, "head": head, "symbols": len(names),
        "imports": score(EXPECTED_IMPORTS, predicted["IMPORTS"]),
        "calls": score(EXPECTED_CALLS, predicted["CALLS"]),
        "affected": score(expected_affected, set(impact_paths)),
        "changed_files_only_caller_recall": len(changed_file_baseline) / len(expected_affected),
    }


if __name__ == "__main__":
    with TemporaryDirectory(prefix="repotrace-fixture-") as directory:
        print(json.dumps(evaluate(Path(directory)), indent=2))
