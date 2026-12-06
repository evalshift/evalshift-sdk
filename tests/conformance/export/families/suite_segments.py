"""Family ``suite_segments``: turning a suite name into one safe path segment."""

from __future__ import annotations

from evalshift.sinks.file import _safe_segment
from tests.conformance.export.core import Case, family, run

_NAMES = [
    "support",
    "support_agent-v2",
    "a/b",
    "a\\b",
    "a/b\\c",
    "../../etc/passwd",
    "..",
    ".",
    "",
    " ",
    "...",
    "....",
    "a..b",
    "a...b",
    "a....b",
    ".hidden",
    "trailing.",
    "trailing. ",
    " lead and trail ",
    ". .",
    "a b",
    "a/../b",
    "C:\\Users\\x",
    "/absolute",
    "\u30b5\u30dd\u30fc\u30c8",
    "caf\u00e9/\U0001f600",
    "a\nb",
    "a\tb",
    "a:b",
    "con",
    "_",
    "x" * 300,
]


@family(
    "suite_segments",
    functions={
        "safe_segment": (
            "evalshift.sinks.file._safe_segment(name): the folder name a suite is written "
            "under, on disk and in a store."
        ),
    },
)
def build() -> list[Case]:
    return [
        run(f"segment_{index:02d}", "safe_segment", _safe_segment, name=name)
        for index, name in enumerate(_NAMES)
    ]
