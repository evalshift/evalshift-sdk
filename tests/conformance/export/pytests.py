"""The Python test list: every test function in ``tests/``, found by reading the source.

The TypeScript SDK keeps a ledger with one row per entry: the TypeScript test that covers it, or
the reason it is not ported. Reading the source with :mod:`ast` (rather than asking pytest to
collect) keeps the list the same on every Python version and with any set of optional
libraries installed. Parametrised cases are one entry: the fixtures carry the cases.
"""

from __future__ import annotations

import ast
from pathlib import Path

#: The exporter's own tests check the export, not the SDK, so they are not in the list.
EXCLUDED = frozenset({"tests/conformance/test_ts_export.py"})


def _test_names(body: list[ast.stmt]) -> list[str]:
    return [
        node.name
        for node in body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    ]


def _ids_in(source: str, rel: str) -> list[str]:
    module = ast.parse(source)
    ids = [f"{rel}::{name}" for name in _test_names(module.body)]
    for node in module.body:
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            ids.extend(f"{rel}::{node.name}::{name}" for name in _test_names(node.body))
    return ids


def python_tests(repo_root: Path) -> list[str]:
    """Sorted ``path::[Class::]function`` ids of every test under ``repo_root/tests``."""
    ids: list[str] = []
    for path in sorted((repo_root / "tests").rglob("test_*.py")):
        rel = path.relative_to(repo_root).as_posix()
        if rel in EXCLUDED:
            continue
        ids.extend(_ids_in(path.read_text(encoding="utf-8"), rel))
    return sorted(ids)


__all__ = ["EXCLUDED", "python_tests"]
