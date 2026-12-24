import os
import shutil
import subprocess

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
