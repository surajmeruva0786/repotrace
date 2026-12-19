"""Build a local repository's parsed module and symbol index."""

import keyword
from collections.abc import Iterable
from pathlib import Path

from repotrace.models import Diagnostic, ParsedModule, RepositoryIndex
from repotrace.parser import parse_module
from repotrace.scanner import ScanLimits, discover_sources, read_source


def _module_name(path: Path, packages: set[Path]) -> tuple[str, str | None, bool]:
    import_root = Path("src") if path.parts[0] == "src" and Path("src") not in packages else Path()
    relative = path.relative_to(import_root)
    is_package = path.name == "__init__.py"
    parts = relative.parent.parts if is_package else relative.with_suffix("").parts
    qualified_name = ".".join(parts) or "__init__"

    package_path = relative.parent
    while package_path.parts:
        if import_root / package_path not in packages:
            return qualified_name, None, is_package
        package_path = package_path.parent

    if not parts or any(not part.isidentifier() or keyword.iskeyword(part) for part in parts):
        return qualified_name, None, is_package
    return qualified_name, qualified_name, is_package


def index_repository(
    repository: str | Path,
    *,
    limits: ScanLimits = ScanLimits(),
    ignore_patterns: Iterable[str] = (),
) -> RepositoryIndex:
    """Scan and parse a local repository with repository-relative diagnostics."""
    root = Path(repository).absolute()
    try:
        root = root.resolve(strict=True)
    except PermissionError:
        # Windows can allow ordinary reads while denying final-path resolution.
        # Discovery and reads still check for links below the requested root.
        pass
    if not root.is_dir():
        raise NotADirectoryError(root)

    paths, diagnostics = discover_sources(root, limits, tuple(ignore_patterns))
    packages = {path.parent for path in paths if path.name == "__init__.py"}
    modules: list[ParsedModule] = []
    remaining_bytes = limits.max_total_bytes
    for path in paths:
        data = read_source(root, path, limits.max_file_bytes, remaining_bytes)
        if isinstance(data, Diagnostic):
            diagnostics.append(data)
            continue
        remaining_bytes -= len(data)
        qualified_name, import_name, is_package = _module_name(path, packages)
        module, parse_diagnostics = parse_module(
            path.as_posix(), data, qualified_name, import_name, is_package
        )
        diagnostics.extend(parse_diagnostics)
        if module is not None:
            modules.append(module)

    diagnostics.sort(key=lambda diagnostic: (diagnostic.path, diagnostic.line or 0, diagnostic.reason))
    return RepositoryIndex(tuple(modules), tuple(diagnostics))
