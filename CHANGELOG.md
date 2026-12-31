# Changelog

## v0.1.0rc1

The first v0.1.0 release candidate runs locally on Python 3.11 or newer. Git is required for commit comparisons. The wheel has no runtime Python dependencies. [Installation and quickstart](README.md)

- Added local Python repository indexing with stable symbol IDs, import and call evidence, and diagnostics.
- Added forward and reverse dependency queries with depth limits and shortest evidence paths.
- Added Git commit impact reports with changed symbols, removed definitions, and potentially affected dependents in text and JSON.
- Added annotated fixture evaluation and a pinned Requests demonstration with reproducible commands and measured results. [Benchmarks](BENCHMARKS.md)
- Added a wheel installation quickstart, a two-commit example, and GitHub Actions wheel checks. [Quickstart](README.md)

Import and call resolution covers the documented static subset of Python. Impact uses tracked Python source from two commits and follows the head dependency graph. Unresolved references and skipped inputs appear in diagnostics. [Supported patterns and limits](SUPPORTED_PATTERNS.md)
