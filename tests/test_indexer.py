import ast
import json
import os
import stat
import subprocess
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from repotrace.indexer import index_repository
from repotrace.scanner import ScanLimits


@pytest.mark.parametrize("source_root", [".", "src"])
def test_flat_and_src_layouts_extract_expected_symbols(tmp_path, source_root):
    package = tmp_path / source_root / "demo"
    package.mkdir(parents=True)
    (package / "__init__.py").touch()
    (package / "leaf.py").write_bytes(
        b"# coding: latin-1\r\nLABEL = 'caf\xe9'\r\n\r\n"
        b"def compute():\r\n    unused = 0\r\n    return LABEL\r\n"
    )
    (package / "service.py").write_text(
        "from .leaf import compute as run\n\n"
        "@(\n    track\n)\ndef process():\n    return run()\n",
        encoding="utf-8",
    )
    (package / "api.py").write_text(
        "import demo.service as service\n\n"
        "def handle():\n    return service.process()\n",
        encoding="utf-8",
    )
    (package / "settings.py").write_text("MODE = 'demo'", encoding="utf-8-sig")
    (package / "extras.py").write_text(
        "async def load():\n    def normalize():\n        return 1\n"
        "    return normalize()\n\nclass Worker:\n    @staticmethod\n"
        "    async def run():\n        return 1\n\ndef obsolete():\n    return 0\n",
        encoding="utf-8",
    )

    result = index_repository(tmp_path)

    assert result.complete
    assert result.diagnostics == ()
    assert [module.import_name for module in result.modules] == [
        "demo", "demo.api", "demo.extras", "demo.leaf", "demo.service", "demo.settings",
    ]
    assert result.modules[0].is_package
    symbols = {symbol.qualified_name: symbol for module in result.modules for symbol in module.symbols}
    assert {
        name: (symbol.kind, symbol.start_line, symbol.end_line, symbol.is_async)
        for name, symbol in symbols.items()
    } == {
        "demo": ("module", 1, 1, False),
        "demo.api": ("module", 1, 4, False),
        "demo.api.handle": ("function", 3, 4, False),
        "demo.extras": ("module", 1, 12, False),
        "demo.extras.load": ("function", 1, 4, True),
        "demo.extras.load.normalize": ("function", 2, 3, False),
        "demo.extras.Worker": ("class", 6, 9, False),
        "demo.extras.Worker.run": ("method", 7, 9, True),
        "demo.extras.obsolete": ("function", 11, 12, False),
        "demo.leaf": ("module", 1, 6, False),
        "demo.leaf.compute": ("function", 4, 6, False),
        "demo.service": ("module", 1, 7, False),
        "demo.service.process": ("function", 3, 7, False),
        "demo.settings": ("module", 1, 1, False),
    }
    leaf = symbols["demo.leaf.compute"]
    assert leaf.path == (Path(source_root) / "demo/leaf.py").as_posix()
    assert json.loads(leaf.id) == [leaf.path, "function", "demo.leaf.compute"]
    assert leaf.parent_id == symbols["demo.leaf"].id
    assert symbols["demo.extras.load.normalize"].parent_id == symbols["demo.extras.load"].id
    assert symbols["demo.extras.Worker.run"].parent_id == symbols["demo.extras.Worker"].id
    assignment = result.modules[3].tree.body[0]
    assert isinstance(assignment, ast.Assign)
    assert ast.literal_eval(assignment.value) == "café"


def test_invalid_oversized_and_excluded_files_allow_valid_files(tmp_path):
    (tmp_path / "a_invalid.py").write_text("def broken(:\n", encoding="utf-8")
    (tmp_path / "b_encoding.py").write_bytes(b"# coding: no-such-encoding\nx = 1\n")
    (tmp_path / "c_large.py").write_bytes(b" " * 129)
    (tmp_path / "skip_data.py").write_text("?", encoding="utf-8")
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "ignored.py").write_text("?", encoding="utf-8")
    (tmp_path / "z_valid.py").write_text(
        "raise RuntimeError('source was executed')\ndef ok():\n    return 1\n", encoding="utf-8"
    )

    result = index_repository(
        tmp_path, limits=ScanLimits(max_file_bytes=128), ignore_patterns=("skip_*.py",)
    )

    assert [module.path for module in result.modules] == ["z_valid.py"]
    assert result.modules[0].symbols[1].qualified_name == "z_valid.ok"
    assert not result.complete
    assert [(item.path, item.reason, item.line) for item in result.diagnostics] == [
        ("a_invalid.py", "syntax_error", 1),
        ("b_encoding.py", "encoding_error", None),
        ("build", "excluded_path", None),
        ("c_large.py", "file_limit", None),
        ("skip_data.py", "excluded_path", None),
    ]


def test_duplicate_scopes_have_distinct_ids_and_line_shifts_preserve_ids(tmp_path):
    path = tmp_path / "sample.py"
    source = (
        "if FLAG:\n    class Choice:\n        def pick(self):\n            pass\n"
        "else:\n    class Choice:\n        def pick(self):\n            pass\n"
        "def unique():\n    pass\n"
    )
    path.write_text(source, encoding="utf-8")
    base = index_repository(tmp_path)
    path.write_text("# new header\n" + source, encoding="utf-8")
    head = index_repository(tmp_path)

    symbols = base.modules[0].symbols
    assert [symbol.id for symbol in symbols] == [symbol.id for symbol in head.modules[0].symbols]
    assert len({symbol.id for symbol in symbols}) == len(symbols)
    _, first_class, first_method, second_class, second_method, unique = symbols
    assert first_method.parent_id == first_class.id
    assert second_method.parent_id == second_class.id
    assert all(symbol.ambiguous for symbol in symbols[1:5])
    assert not unique.ambiguous
    assert [diagnostic.line for diagnostic in base.diagnostics] == [2, 6]
    assert {diagnostic.reason for diagnostic in base.diagnostics} == {"ambiguous_binding"}
    assert base.complete


def test_file_count_entry_count_and_total_bytes_are_bounded(tmp_path):
    for name in ("b.py", "a.py", "c.py"):
        (tmp_path / name).write_bytes(b"pass\n")

    by_count = index_repository(tmp_path, limits=ScanLimits(max_files=1))
    by_bytes = index_repository(tmp_path, limits=ScanLimits(max_total_bytes=5))
    by_entries = index_repository(tmp_path, limits=ScanLimits(max_entries=2))

    assert [module.path for module in by_count.modules] == ["a.py"]
    assert [module.path for module in by_bytes.modules] == ["a.py"]
    assert by_entries.modules == ()
    assert [(item.path, item.reason) for item in by_count.diagnostics] == [("b.py", "file_count_limit")]
    assert [(item.path, item.reason) for item in by_bytes.diagnostics] == [
        ("b.py", "total_bytes_limit"), ("c.py", "total_bytes_limit"),
    ]
    assert [(item.path, item.reason) for item in by_entries.diagnostics] == [(".", "entry_limit")]
    assert not (by_count.complete or by_bytes.complete or by_entries.complete)


def test_nonpackage_paths_are_parsed_without_import_names(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "tool.py").write_bytes(b"def run():\n    pass\n")

    (module,) = index_repository(tmp_path).modules

    assert module.import_name is None
    assert module.symbols[1].qualified_name == "scripts.tool.run"


def test_symlinked_python_file_is_reported_and_never_parsed(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "private.py"
    outside.write_bytes(b"def private():\n    pass\n")
    (root / "valid.py").write_bytes(b"pass\n")
    try:
        (root / "linked.py").symlink_to(outside)
    except OSError as error:
        if getattr(error, "winerror", None) != 1314:
            raise
        # Exercise the same entry metadata on Windows accounts without symlink privilege.
        (root / "linked.py").write_bytes(outside.read_bytes())
        scandir = os.scandir

        @contextmanager
        def scandir_with_link(path):
            with scandir(path) as entries:
                yield (
                    SimpleNamespace(name=entry.name, path=entry.path, stat=link_status)
                    if entry.name == "linked.py" else entry
                    for entry in entries
                )

        def link_status(*, follow_symlinks):
            assert not follow_symlinks
            return SimpleNamespace(st_mode=stat.S_IFLNK)

        monkeypatch.setattr(os, "scandir", scandir_with_link)

    result = index_repository(root)

    assert [module.path for module in result.modules] == ["valid.py"]
    assert [(item.path, item.reason) for item in result.diagnostics] == [("linked.py", "symlink")]
    assert not result.complete


def test_linked_directory_is_reported_and_never_traversed(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "private.py").write_bytes(b"def private():\n    pass\n")
    (root / "valid.py").write_bytes(b"pass\n")
    link = root / "linked"
    if os.name == "nt":
        creation = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
             "try { New-Item -ItemType Junction -Path $env:REPOTRACE_TEST_LINK "
             "-Target $env:REPOTRACE_TEST_TARGET -ErrorAction Stop | Out-Null } "
             "catch { if ($_.Exception.NativeErrorCode -eq 5) { exit 5 }; throw }"],
            env={**os.environ, "REPOTRACE_TEST_LINK": str(link), "REPOTRACE_TEST_TARGET": str(outside)},
            timeout=10,
        )
        if creation.returncode == 5:
            pytest.skip("Temporary junction creation is unavailable")
        creation.check_returncode()
    else:
        link.symlink_to(outside, target_is_directory=True)

    result = index_repository(root)

    assert [module.path for module in result.modules] == ["valid.py"]
    assert [(item.path, item.reason) for item in result.diagnostics] == [("linked", "symlink")]
    assert not result.complete
