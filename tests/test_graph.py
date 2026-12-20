from pathlib import Path

import pytest

from repotrace.graph import build_graph
from repotrace.indexer import index_repository


def write_sources(root: Path, sources: dict[str, str]) -> None:
    for path, source in sources.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(source, encoding="utf-8")


@pytest.mark.parametrize("source_root", [".", "src"])
def test_import_edges_preserve_direction_and_alias_locations(tmp_path, source_root):
    write_sources(tmp_path / source_root, {
        "demo/__init__.py": "from . import leaf\n",
        "demo/api.py": (
            "import demo.service as svc\n"
            "from demo.leaf import (\n"
            "    compute as run,\n"
            "    Worker,\n"
            ")\n"
        ),
        "demo/leaf.py": "def compute():\n    pass\n\nclass Worker:\n    pass\n",
        "demo/nested/__init__.py": "",
        "demo/nested/client.py": "from .. import leaf as data\n",
        "demo/service.py": "from .leaf import compute as run\nimport demo.api\n",
    })
    index = index_repository(tmp_path)
    graph = build_graph(index)

    assert graph.complete and graph.diagnostics == ()
    assert all(edge.kind == "IMPORTS" for edge in graph.edges)
    actual = {
        (graph.nodes[edge.source_id].qualified_name, graph.nodes[edge.target_id].qualified_name,
         edge.line, edge.column, edge.resolution_method)
        for edge in graph.edges
    }
    assert actual == {
        ("demo", "demo.leaf", 1, 15, "from_submodule"),
        ("demo.api", "demo.service", 1, 8, "import_module"),
        ("demo.api", "demo.leaf", 3, 5, "from_module"),
        ("demo.api", "demo.leaf.compute", 3, 5, "from_symbol"),
        ("demo.api", "demo.leaf", 4, 5, "from_module"),
        ("demo.api", "demo.leaf.Worker", 4, 5, "from_symbol"),
        ("demo.nested.client", "demo", 1, 16, "from_module"),
        ("demo.nested.client", "demo.leaf", 1, 16, "from_submodule"),
        ("demo.service", "demo.leaf", 1, 19, "from_module"),
        ("demo.service", "demo.leaf.compute", 1, 19, "from_symbol"),
        ("demo.service", "demo.api", 2, 8, "import_module"),
    }
    assert len(graph.edges) == len(actual)
    for edge in graph.edges:
        assert edge in graph.forward[edge.source_id]
        assert edge in graph.reverse[edge.target_id]
        assert edge.path == graph.nodes[edge.source_id].path
    assert build_graph(index_repository(tmp_path)).to_report() == graph.to_report()


def test_resolution_diagnoses_collisions_and_unsupported_imports(tmp_path):
    write_sources(tmp_path, {
        "dup/__init__.py": "",
        "dup/child.py": "",
        "src/dup/__init__.py": "",
        "pkg/__init__.py": "def sibling():\n    pass\nfrom third_party import forwarded\n",
        "pkg/sibling.py": "",
        "target.py": "def shadowed():\n    pass\nif condition:\n    shadowed = None\n"
                     "def repeated():\n    pass\ndef repeated():\n    pass\n",
        "consumer.py": (
            "import dup.child\n"
            "import absent\n"
            "from target import absent\n"
            "from . import detached\n"
            "from pkg import sibling\n"
            "from pkg import forwarded\n"
            "from pkg import *\n"
            "if condition:\n    import target\n"
            "def nested():\n    import target\n"
            "from target import shadowed, repeated\n"
        ),
    })
    graph = build_graph(index_repository(tmp_path))

    assert graph.complete
    collisions = [(item.path, item.reference) for item in graph.diagnostics if item.reason == "module_collision"]
    assert collisions == [("dup/__init__.py", "dup"), ("src/dup/__init__.py", "dup")]
    assert {
        (item.line, item.reason, item.reference)
        for item in graph.diagnostics if item.path == "consumer.py"
    } == {
        (1, "ambiguous_module", "dup.child"),
        (2, "external_or_missing", "absent"),
        (3, "external_or_missing", "target.absent"),
        (4, "invalid_relative_import", ".detached"),
        (5, "ambiguous_binding", "pkg.sibling"),
        (6, "unsupported_binding", "pkg.forwarded"),
        (7, "unsupported_wildcard_import", "pkg.*"),
        (9, "unsupported_import_scope", "target"),
        (11, "unsupported_import_scope", "target"),
        (12, "ambiguous_binding", "target.shadowed"),
        (12, "ambiguous_binding", "target.repeated"),
    }
    assert {(edge.path, edge.line) for edge in graph.edges} == {
        ("consumer.py", 3), ("consumer.py", 5), ("consumer.py", 6), ("consumer.py", 12),
    }
    assert all(edge.resolution_method == "from_module" for edge in graph.edges)
