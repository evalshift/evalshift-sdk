"""Export what the TypeScript SDK must reproduce, from the real Python implementation.

``python -m tests.conformance.export`` writes ``conformance/`` at the repo root: one fixture file
per family, the Python test list and a manifest. ``--check`` writes nothing and exits 1 when
the committed files differ from a fresh export. See ``conformance/README.md``.
"""

from __future__ import annotations

from pathlib import Path

import evalshift
from evalshift.sinks.toolset import SIDECAR_SCHEMA_VERSION
from tests.conformance.export import families as _families  # noqa: F401  (registers them)
from tests.conformance.export.core import ENCODING, FAMILIES, OUT_DIR, REPO_ROOT, dump, render
from tests.conformance.export.pytests import python_tests


def build_all() -> dict[str, str]:
    """Every exported file as ``{path relative to conformance/: exact text}``."""
    tests = python_tests(REPO_ROOT)
    names = sorted(FAMILIES)
    files = {f"fixtures/{name}.json": render(FAMILIES[name]) for name in names}
    files["python-tests.json"] = dump(
        {"sdk_version": evalshift.__version__, "count": len(tests), "tests": tests}
    )
    files["manifest.json"] = dump(
        {
            "sdk_version": evalshift.__version__,
            "schema_version": evalshift.SCHEMA_VERSION,
            "sidecar_schema_version": SIDECAR_SCHEMA_VERSION,
            "encoding": ENCODING,
            "families": names,
            "python_test_count": len(tests),
        }
    )
    return files


def stale(out_dir: Path = OUT_DIR) -> list[str]:
    """What differs between ``out_dir`` and a fresh export; empty when it is up to date."""
    files = build_all()
    problems: list[str] = []
    for rel, text in sorted(files.items()):
        path = out_dir / rel
        if not path.is_file():
            problems.append(f"missing: {rel}")
        elif path.read_text(encoding="utf-8") != text:
            problems.append(f"stale: {rel}")
    fixtures = out_dir / "fixtures"
    if fixtures.is_dir():
        for path in sorted(fixtures.glob("*.json")):
            if f"fixtures/{path.name}" not in files:
                problems.append(f"unexpected: fixtures/{path.name}")
    return problems


def write(out_dir: Path = OUT_DIR) -> list[str]:
    """Write every exported file under ``out_dir``; return the relative paths that changed."""
    changed: list[str] = []
    for rel, text in sorted(build_all().items()):
        path = out_dir / rel
        if path.is_file() and path.read_text(encoding="utf-8") == text:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        changed.append(rel)
    return changed


__all__ = ["build_all", "stale", "write"]
