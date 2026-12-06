"""``python -m tests.conformance.export [--check]``."""

from __future__ import annotations

import sys

from tests.conformance.export import stale, write


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        problems = stale()
        for problem in problems:
            print(problem)
        if problems:
            print("conformance/ is out of date; run: uv run python -m tests.conformance.export")
            return 1
        print("conformance/ is up to date")
        return 0
    if argv:
        print("usage: python -m tests.conformance.export [--check]")
        return 2
    changed = write()
    for rel in changed:
        print(f"wrote conformance/{rel}")
    if not changed:
        print("conformance/ already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
