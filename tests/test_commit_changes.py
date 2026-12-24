import json
import os
import shutil
import subprocess
import sysconfig
from pathlib import Path

import pytest

from repotrace.changes import LineRange, compare_commits
from repotrace.git_snapshots import GitSnapshotError
from repotrace.scanner import ScanLimits


def git(repository, *args):
    result = subprocess.run(
        ["git", "-c", "user.name=RepoTrace Tests", "-c", "user.email=test@example.invalid",
         "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}",
         *args], cwd=repository, capture_output=True, check=True, timeout=15,
    )
    return result.stdout


@pytest.fixture
def repository(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("Git is unavailable")
    git(tmp_path, "init", "-q")
    return tmp_path


def commit(repository, message):
    git(repository, "add", "-A")
    git(repository, "commit", "-qm", message)
    return git(repository, "rev-parse", "HEAD").strip().decode("ascii")


def test_changes_map_to_the_correct_commit_and_leave_dirty_checkout_alone(repository):
    package = repository / "src" / "demo"
    package.mkdir(parents=True)
    (package / "__init__.py").write_bytes(b"")
    leaf = package / "leaf.py"
    extras = package / "extras.py"
    settings = package / "settings.py"
    (package / "service.py").write_bytes(b"from .leaf import compute\ndef caller():\n    return compute()\n")
    leaf.write_bytes(b"def compute():\n    unused = 0\n    return 1\n")
    extras.write_bytes(b"async def task():\n    return 1\n\ndef obsolete():\n    return 0\n")
    settings.write_bytes(b"MODE = 'base'\n")
    base = commit(repository, "base")

    leaf.write_bytes(b"def compute():\n    return 1\n")
    extras.write_bytes(b"async def task():\n    inserted = 1\n    return 1\n\n")
    settings.write_bytes(b"MODE = 'head'\n")
    head = commit(repository, "head")

    leaf.write_bytes(b"def dirty():\n    pass\n")
    settings.write_bytes(b"MODE = 'staged'\n")
    git(repository, "add", "src/demo/settings.py")
    settings.write_bytes(b"MODE = 'unstaged'\n")
    (repository / "untracked.py").write_bytes(b"pass\n")
    state_commands = [("status", "--porcelain=v1", "-z"), ("ls-files", "--stage", "-z"), ("rev-parse", "HEAD")]
    before_state = [git(repository, *args) for args in state_commands]

    result = compare_commits(repository, "HEAD~1", "HEAD")

    assert [git(repository, *args) for args in state_commands] == before_state
    assert leaf.read_bytes() == b"def dirty():\n    pass\n"
    assert settings.read_bytes() == b"MODE = 'unstaged'\n"
    assert (repository / "untracked.py").read_bytes() == b"pass\n"
    assert (result.base_commit, result.head_commit) == (base, head)
    assert result.complete
    assert [(entry.path, entry.status) for entry in result.paths] == [
        ("src/demo/extras.py", "M"), ("src/demo/leaf.py", "M"), ("src/demo/settings.py", "M"),
    ]
    assert {change.symbol.qualified_name: (change.base_lines, change.head_lines)
            for change in result.changed_symbols} == {
        "demo.extras.task": ((), (LineRange(2, 2),)),
        "demo.leaf.compute": ((LineRange(2, 2),), ()),
        "demo.settings": ((LineRange(1, 1),), (LineRange(1, 1),)),
    }
    (obsolete,) = result.removed_symbols
    assert (obsolete.qualified_name, obsolete.start_line, obsolete.end_line) == ("demo.extras.obsolete", 4, 5)
    (diagnostic,) = result.diagnostics
    assert (diagnostic.reason, diagnostic.line, diagnostic.owner_id) == ("removed_symbol", 4, obsolete.id)
    assert {module.import_name for module in result.head_index.modules} == {
        "demo", "demo.extras", "demo.leaf", "demo.service", "demo.settings",
    }


def test_removal_addition_and_scan_limits(repository):
    original = repository / "old file.py"
    original.write_bytes(b"def moved():\n    return 1\n")
    large = repository / "large.py"
    large.write_bytes(b"# old\n")
    base = commit(repository, "base")
    original.rename(repository / "new file.py")
    large.write_bytes(b"#" * 100)
    head = commit(repository, "head")

    result = compare_commits(repository, base, head, limits=ScanLimits(max_file_bytes=40))

    assert not result.complete
    assert {entry.path: entry.status for entry in result.paths} == {
        "large.py": "M", "new file.py": "A", "old file.py": "D",
    }
    (change,) = result.changed_symbols
    assert change.symbol.path == "new file.py"
    assert change.head_lines == (LineRange(1, 2),)
    assert {item.reason for item in result.diagnostics} == {"removed_file", "removed_symbol", "file_limit"}
    assert {symbol.kind for symbol in result.removed_symbols} == {"module", "function"}


def test_revision_must_resolve_to_a_commit(repository):
    (repository / "source.py").write_bytes(b"pass\n")
    head = commit(repository, "head")
    blob = git(repository, "rev-parse", "HEAD:source.py").strip().decode("ascii")
    for revision in ("--help", blob):
        with pytest.raises(GitSnapshotError):
            compare_commits(repository, revision, head)


def test_decorator_changes_use_innermost_span_and_expensive_diffs_are_reported(repository):
    source = repository / "source.py"
    expensive = repository / "expensive.py"
    source.write_bytes(b"def outer():\n    @before\n    def inner():\n        pass\n    return inner\n")
    expensive.write_bytes(b"# old\n" + b"# repeated\n" * 1500)
    base = commit(repository, "base")
    source.write_bytes(b"def outer():\n    @after\n    def inner():\n        pass\n    return inner\n")
    expensive.write_bytes(b"# new\n" + b"# repeated\n" * 1500)
    head = commit(repository, "head")
    git(repository, "config", "diff.external", "repotrace-missing-external-diff")

    result = compare_commits(repository, base, head)

    (change,) = result.changed_symbols
    assert change.symbol.qualified_name == "source.outer.inner"
    assert change.base_lines == change.head_lines == (LineRange(2, 2),)
    assert not result.complete
    assert [(item.path, item.reason) for item in result.diagnostics] == [("expensive.py", "diff_limit")]


def impact_cli(repository, *args):
    executable_name = "repotrace.exe" if os.name == "nt" else "repotrace"
    executable = Path(sysconfig.get_path("scripts")) / executable_name
    return subprocess.run(
        [str(executable), "impact", ".", *args], cwd=repository, capture_output=True,
        text=True, timeout=30,
    )


def test_impact_cli_reports_callers_paths_removals_and_skipped_sources(repository):
    package = repository / "src" / "demo"
    package.mkdir(parents=True)
    (package / "__init__.py").write_bytes(b"")
    leaf = package / "leaf.py"
    leaf.write_bytes(b"def compute():\n    unused = 0\n    return 1\n")
    service = package / "service.py"
    service.write_bytes(b"from .leaf import compute as run\ndef process():\n    return run()\n")
    (package / "api.py").write_bytes(
        b"import demo.service as service\ndef handle():\n    return service.process()\n"
    )
    obsolete = package / "obsolete.py"
    obsolete.write_bytes(b"KEEP = True\n\ndef old():\n    return 0\n")
    base = commit(repository, "base")

    leaf.write_bytes(b"def compute():\n    return 1\n")
    obsolete.write_bytes(b"KEEP = True\n\n")
    (package / "oversize.py").write_bytes(b"#" * (ScanLimits().max_file_bytes + 1))
    head = commit(repository, "head")
    service.write_bytes(b"def process():\n    return 'working tree only'\n")

    args = ("--base", base, "--head", head)
    result = impact_cli(repository, *args, "--json")
    assert result.returncode == 0 and result.stderr == ""
    assert result.stdout == impact_cli(repository, *args, "--json").stdout
    report = json.loads(result.stdout)
    assert report["schema_version"] == 1 and report["complete"] is False
    assert (report["base_commit"], report["head_commit"], report["depth"]) == (base, head, 3)
    (change,) = report["changed_symbols"]
    assert change["symbol"]["qualified_name"] == "demo.leaf.compute"
    assert change["base_lines"] == [{"start_line": 2, "end_line": 2}]
    assert change["head_lines"] == []
    assert [(item["qualified_name"], item["start_line"], item["end_line"])
            for item in report["removed_symbols"]] == [("demo.obsolete.old", 3, 4)]
    assert [(item["path"], item["reason"]) for item in report["diagnostics"]] == [
        ("src/demo/obsolete.py", "removed_symbol"), ("src/demo/oversize.py", "file_limit"),
    ]

    affected = {item["symbol"]["qualified_name"]: item for item in report["affected_symbols"]}
    assert {name: (item["distance"], item["classification"]) for name, item in affected.items()} == {
        "demo.service": (1, "direct"), "demo.service.process": (1, "direct"),
        "demo.api": (2, "indirect"), "demo.api.handle": (2, "indirect"),
    }
    target = change["symbol"]["id"]
    assert {item["changed_symbol_id"] for item in affected.values()} == {target}
    path = affected["demo.api.handle"]["evidence"]
    assert [(edge["kind"], edge["path"], edge["line"], edge["column"]) for edge in path] == [
        ("CALLS", "src/demo/api.py", 3, 12), ("CALLS", "src/demo/service.py", 3, 12),
    ]
    assert path[0]["source_id"] == affected["demo.api.handle"]["symbol"]["id"]
    assert path[0]["target_id"] == path[1]["source_id"] == affected["demo.service.process"]["symbol"]["id"]
    assert path[1]["target_id"] == target

    text = impact_cli(repository, *args)
    assert text.returncode == 0
    assert "(partial)" in text.stdout
    assert "direct 1  demo.service.process" in text.stdout
    assert "indirect 2  demo.api.handle" in text.stdout
    assert "demo.api.handle --CALLS--> demo.service.process [src/demo/api.py:3:12]" in text.stdout
    assert "src/demo/obsolete.py:3: removed_symbol" in text.stdout
    assert "src/demo/oversize.py: file_limit" in text.stdout
    limited = impact_cli(repository, *args, "--depth", "1", "--json")
    assert limited.returncode == 0
    assert {item["distance"] for item in json.loads(limited.stdout)["affected_symbols"]} == {1}


def test_impact_cli_empty_result_and_exit_codes(repository):
    (repository / "source.py").write_bytes(b"pass\n")
    commit(repository, "base")

    empty = impact_cli(repository, "--base", "HEAD", "--head", "HEAD", "--json")
    assert empty.returncode == 0
    report = json.loads(empty.stdout)
    assert report["complete"] is True and report["affected_symbols"] == []
    assert report["changed_symbols"] == [] and report["changed_paths"] == []

    invalid = impact_cli(repository, "--base", "HEAD", "--json")
    assert invalid.returncode == 2 and invalid.stdout == ""
    missing = impact_cli(repository, "--base", "missing", "--head", "HEAD", "--json")
    assert missing.returncode == 1 and missing.stdout == "" and "Git rev-parse failed" in missing.stderr


def test_impact_uses_the_nearest_of_multiple_changed_symbols(repository):
    source = repository / "chain.py"
    template = (
        "def leaf():\n    return {value}\n\n"
        "def bridge():\n    return leaf() + {offset}\n\n"
        "def caller():\n    return bridge()\n"
    )
    source.write_text(template.format(value=1, offset=0), encoding="utf-8")
    base = commit(repository, "base")
    source.write_text(template.format(value=2, offset=1), encoding="utf-8")
    head = commit(repository, "head")

    result = impact_cli(repository, "--base", base, "--head", head, "--json")
    assert result.returncode == 0
    report = json.loads(result.stdout)
    seeds = {item["symbol"]["qualified_name"]: item["symbol"]["id"] for item in report["changed_symbols"]}
    assert set(seeds) == {"chain.leaf", "chain.bridge"}
    (affected,) = report["affected_symbols"]
    assert affected["symbol"]["qualified_name"] == "chain.caller"
    assert affected["distance"] == 1 and affected["changed_symbol_id"] == seeds["chain.bridge"]
