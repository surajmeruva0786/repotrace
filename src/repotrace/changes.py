"""Map changes between two commit snapshots to stable Python symbols."""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from difflib import SequenceMatcher
from fnmatch import fnmatchcase
from io import StringIO
from pathlib import Path, PurePosixPath

from repotrace.git_snapshots import ChangedPath, GitSnapshots, TreeBlob
from repotrace.indexer import module_details
from repotrace.models import Diagnostic, ParsedModule, RepositoryIndex, Symbol
from repotrace.parser import decode_source, parse_source
from repotrace.scanner import EXCLUDED_DIRECTORIES, ScanLimits

MAX_FILE_LINE_PAIRS = 2_000_000
MAX_TOTAL_LINE_PAIRS = 10_000_000


@dataclass(frozen=True)
class LineRange:
    start_line: int
    end_line: int


@dataclass(frozen=True)
class ChangedSymbol:
    symbol: Symbol
    base_lines: tuple[LineRange, ...]
    head_lines: tuple[LineRange, ...]


@dataclass(frozen=True)
class CommitChanges:
    base_commit: str
    head_commit: str
    paths: tuple[ChangedPath, ...]
    changed_symbols: tuple[ChangedSymbol, ...]
    removed_symbols: tuple[Symbol, ...]
    head_index: RepositoryIndex
    diagnostics: tuple[Diagnostic, ...]
    complete: bool


def _excluded(path: PurePosixPath, patterns: tuple[str, ...]) -> bool:
    return any(parent.name in EXCLUDED_DIRECTORIES for parent in path.parents) or any(
        fnmatchcase(candidate.as_posix(), pattern)
        for candidate in (path, *path.parents) for pattern in patterns
    )


def _snapshot(
    git: GitSnapshots, tree: dict[str, TreeBlob], changed: set[str], limits: ScanLimits,
    patterns: tuple[str, ...], *, head: bool,
) -> tuple[RepositoryIndex, dict[str, str]]:
    diagnostics: list[Diagnostic] = []
    if len(tree) > limits.max_entries:
        diagnostics.append(Diagnostic(".", "entry_limit"))

    paths = []
    for path in sorted(tree)[:limits.max_entries]:
        relative = PurePosixPath(path)
        if relative.suffix != ".py" or _excluded(relative, patterns):
            continue
        if tree[path].regular:
            paths.append(path)
        elif head or path in changed:
            diagnostics.append(Diagnostic(path, "unsupported_file_type"))

    if len(paths) > limits.max_files:
        diagnostics.append(Diagnostic(paths[limits.max_files], "file_count_limit"))
        del paths[limits.max_files:]
    packages = {PurePosixPath(path).parent for path in paths if PurePosixPath(path).name == "__init__.py"}
    selected = []
    remaining = limits.max_total_bytes
    for path in paths:
        if not head and path not in changed:
            continue
        blob = tree[path]
        if blob.size > limits.max_file_bytes:
            diagnostics.append(Diagnostic(path, "file_limit"))
        elif blob.size > remaining:
            diagnostics.append(Diagnostic(path, "total_bytes_limit"))
        else:
            selected.append(path)
            remaining -= blob.size

    sources: dict[str, str] = {}
    modules: list[ParsedModule] = []
    blobs = git.blobs([tree[path] for path in selected])
    for path in selected:
        source = decode_source(path, blobs[tree[path].oid])
        if isinstance(source, Diagnostic):
            diagnostics.append(source)
            continue
        if path in changed:
            sources[path] = source
        details = module_details(PurePosixPath(path), packages)
        module, issues = parse_source(path, source, *details)
        diagnostics.extend(issues)
        if module is not None:
            modules.append(module)
    return RepositoryIndex(tuple(modules), tuple(diagnostics)), sources


def _owners(module: ParsedModule, ranges: Iterable[range]) -> Iterator[tuple[int, Symbol]]:
    definitions = sorted(module.symbols[1:], key=lambda symbol: symbol.start_line)
    starts = [symbol.start_line for symbol in definitions]
    by_id = {symbol.id: symbol for symbol in module.symbols}
    for changed in ranges:
        for line in changed:
            nearest = bisect_right(starts, line) - 1
            symbol = definitions[nearest] if nearest >= 0 else module.symbols[0]
            while line > symbol.end_line and symbol.parent_id is not None:
                symbol = by_id[symbol.parent_id]
            yield line, symbol


def index_commit(repository: str | Path, revision: str) -> RepositoryIndex:
    """Index tracked Python files from one commit using the comparison scan limits."""
    git = GitSnapshots(repository)
    commit = git.commit(revision)
    index, _ = _snapshot(git, git.tree(commit), set(), ScanLimits(), (), head=True)
    return index


def _ranges(lines: list[int]) -> tuple[LineRange, ...]:
    result: list[LineRange] = []
    for line in lines:
        if result and result[-1].end_line + 1 == line:
            result[-1] = LineRange(result[-1].start_line, line)
        else:
            result.append(LineRange(line, line))
    return tuple(result)


def compare_commits(
    repository: str | Path, base: str, head: str, *, limits: ScanLimits = ScanLimits(),
    ignore_patterns: Iterable[str] = (),
) -> CommitChanges:
    """Compare tracked Python files and return changed symbols and the parsed head index."""
    git = GitSnapshots(repository)
    base_commit, head_commit = git.commit(base), git.commit(head)
    patterns = tuple(ignore_patterns)
    paths = tuple(change for change in git.changes(base_commit, head_commit)
                  if PurePosixPath(change.path).suffix == ".py")
    changed = {change.path for change in paths if not _excluded(PurePosixPath(change.path), patterns)}
    base_tree, head_tree = git.tree(base_commit), git.tree(head_commit)
    base_index, base_sources = _snapshot(git, base_tree, changed, limits, patterns, head=False)
    head_index, head_sources = _snapshot(git, head_tree, changed, limits, patterns, head=True)
    base_modules = {module.path: module for module in base_index.modules}
    head_modules = {module.path: module for module in head_index.modules}
    diagnostics = {*base_index.diagnostics, *head_index.diagnostics}
    old_lines: dict[str, list[int]] = defaultdict(list)
    new_lines: dict[str, list[int]] = defaultdict(list)
    removed: list[Symbol] = []
    remaining_work = MAX_TOTAL_LINE_PAIRS
    complete = base_index.complete and head_index.complete

    for change in paths:
        path = change.path
        if path not in changed:
            diagnostics.add(Diagnostic(path, "excluded_path"))
            continue
        before, after = base_modules.get(path), head_modules.get(path)
        after_ids = {symbol.id for symbol in after.symbols if not symbol.ambiguous} if after else set()
        after_names = {(symbol.kind, symbol.qualified_name) for symbol in after.symbols} if after else set()

        if after is None and change.status == "D":
            old_module = before.symbols[0] if before else None
            diagnostics.add(Diagnostic(path, "removed_file", 1, old_module.id if old_module else None))
        if before and (after or change.status == "D"):
            for symbol in before.symbols:
                if symbol.ambiguous or (symbol.kind, symbol.qualified_name) in after_names:
                    continue
                removed.append(symbol)
                if symbol.kind != "module":
                    diagnostics.add(Diagnostic(path, "removed_symbol", symbol.start_line,
                                               symbol.id, symbol.qualified_name))

        if ((path in base_tree and path not in base_sources)
                or (path in head_tree and path not in head_sources)):
            continue
        old = list(StringIO(base_sources.get(path, "")))
        new = list(StringIO(head_sources.get(path, "")))
        work = len(old) * len(new)
        if old == new:
            continue
        if work > min(MAX_FILE_LINE_PAIRS, remaining_work):
            diagnostics.add(Diagnostic(path, "diff_limit"))
            complete = False
            continue
        remaining_work -= work
        opcodes = [item for item in SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
                   if item[0] != "equal"]

        if before:
            ranges = (range(start + 1, end + 1) for _, start, end, _, _ in opcodes)
            for line, symbol in _owners(before, ranges):
                if symbol.id in after_ids:
                    old_lines[symbol.id].append(line)
                elif symbol.ambiguous or (symbol.kind, symbol.qualified_name) in after_names:
                    diagnostics.add(Diagnostic(path, "ambiguous_changed_symbol", symbol.start_line,
                                               symbol.id, symbol.qualified_name))
                    complete = False
        if after:
            ranges = (range(start + 1, end + 1) for _, _, _, start, end in opcodes)
            for line, symbol in _owners(after, ranges):
                if symbol.ambiguous:
                    diagnostics.add(Diagnostic(path, "ambiguous_changed_symbol", symbol.start_line,
                                               symbol.id, symbol.qualified_name))
                    complete = False
                else:
                    new_lines[symbol.id].append(line)

    symbols = tuple(
        ChangedSymbol(symbol, _ranges(old_lines[symbol.id]), _ranges(new_lines[symbol.id]))
        for module in head_index.modules for symbol in module.symbols
        if symbol.id in old_lines or symbol.id in new_lines
    )
    ordered = tuple(sorted(diagnostics, key=lambda item: (
        item.path, item.line or 0, item.reason, item.reference or "", item.owner_id or "",
    )))
    return CommitChanges(
        base_commit, head_commit, paths, symbols, tuple(removed), head_index, ordered, complete,
    )
