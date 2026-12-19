"""Discover and read bounded Python sources from a local repository."""

import os
import stat
from dataclasses import dataclass
from fnmatch import fnmatchcase
from itertools import islice
from pathlib import Path

from repotrace.models import Diagnostic

EXCLUDED_DIRECTORIES = frozenset({
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    "build", "dist", ".pytest_cache",
})


@dataclass(frozen=True)
class ScanLimits:
    max_entries: int = 50_000
    max_files: int = 10_000
    max_file_bytes: int = 1_048_576
    max_total_bytes: int = 16_777_216

    def __post_init__(self) -> None:
        if min(self.max_entries, self.max_files, self.max_file_bytes, self.max_total_bytes) < 1:
            raise ValueError("Scan limits must be positive")


def _is_link(status: os.stat_result) -> bool:
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _unlinked_stat(root: Path, relative: Path) -> os.stat_result | None:
    """Check each component under the selected root before accessing a path."""
    path = root
    status = path.lstat()
    for part in relative.parts:
        if _is_link(status):
            return None
        path /= part
        status = path.lstat()
    return None if _is_link(status) else status


def discover_sources(
    root: Path, limits: ScanLimits, ignore_patterns: tuple[str, ...]
) -> tuple[list[Path], list[Diagnostic]]:
    paths: list[Path] = []
    diagnostics: list[Diagnostic] = []
    directories = [root]
    remaining_entries = limits.max_entries

    while directories:
        directory = directories.pop()
        relative = directory.relative_to(root)
        relative_directory = relative.as_posix()
        try:
            if _unlinked_stat(root, relative) is None:
                diagnostics.append(Diagnostic(relative_directory, "symlink"))
                continue
            with os.scandir(directory) as listing:
                entries = list(islice(listing, remaining_entries + 1))
        except OSError:
            diagnostics.append(Diagnostic(relative_directory, "unreadable_path"))
            continue

        if len(entries) > remaining_entries:
            diagnostics.append(Diagnostic(relative_directory, "entry_limit"))
            break
        remaining_entries -= len(entries)

        children = []
        for entry in sorted(entries, key=lambda entry: entry.name):
            path = Path(entry.path)
            relative = path.relative_to(root)
            name = relative.as_posix()
            try:
                status = entry.stat(follow_symlinks=False)
            except OSError:
                diagnostics.append(Diagnostic(name, "unreadable_path"))
                continue

            if _is_link(status):
                diagnostics.append(Diagnostic(name, "symlink"))
            elif any(fnmatchcase(name, pattern) for pattern in ignore_patterns):
                diagnostics.append(Diagnostic(name, "excluded_path"))
            elif stat.S_ISDIR(status.st_mode):
                if path.name in EXCLUDED_DIRECTORIES:
                    diagnostics.append(Diagnostic(name, "excluded_path"))
                else:
                    children.append(path)
            elif path.suffix == ".py":
                if stat.S_ISREG(status.st_mode):
                    paths.append(relative)
                else:
                    diagnostics.append(Diagnostic(name, "unsupported_file_type"))
        directories.extend(reversed(children))

    paths.sort(key=Path.as_posix)
    if len(paths) > limits.max_files:
        diagnostics.append(Diagnostic(paths[limits.max_files].as_posix(), "file_count_limit"))
        del paths[limits.max_files:]
    return paths, diagnostics


def read_source(root: Path, relative: Path, max_bytes: int, remaining_bytes: int) -> bytes | Diagnostic:
    path = root / relative
    name = relative.as_posix()
    try:
        status = _unlinked_stat(root, relative)
        if status is None:
            return Diagnostic(name, "symlink")
        if not stat.S_ISREG(status.st_mode):
            return Diagnostic(name, "unsupported_file_type")

        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as source:
            opened = os.fstat(source.fileno())
            current = _unlinked_stat(root, relative)
            if (
                current is None
                or not stat.S_ISREG(opened.st_mode)
                or not os.path.samestat(status, opened)
                or not os.path.samestat(current, opened)
            ):
                return Diagnostic(name, "changed_path")
            if opened.st_size > max_bytes:
                return Diagnostic(name, "file_limit")
            if opened.st_size > remaining_bytes:
                return Diagnostic(name, "total_bytes_limit")

            data = source.read(opened.st_size)
            after_read = os.fstat(source.fileno())
            if (
                len(data) != opened.st_size
                or after_read.st_size != opened.st_size
                or after_read.st_mtime_ns != opened.st_mtime_ns
            ):
                return Diagnostic(name, "changed_path")
    except OSError:
        return Diagnostic(name, "unreadable_path")
    return data
