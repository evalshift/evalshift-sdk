"""Cases, families and the rendering of one fixture file.

A *family* is one fixture file: a set of named functions and the cases recorded for them. A
*case* is one call, made against the real SDK when the exporter runs, with what it returned or
raised. Nothing here is written by hand except the inputs.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

import evalshift
from tests.conformance.export.js_json import encode

#: The value encoding of every ``args`` and ``expect`` (see :mod:`.js_json`).
ENCODING = "js_json/1"

#: The Python SDK checkout.
REPO_ROOT = Path(__file__).resolve().parents[3]

#: Where the export is committed. Outside ``src/`` and outside the wheel.
OUT_DIR = REPO_ROOT / "conformance"


@dataclass(frozen=True)
class Case:
    """One recorded call. ``args`` and ``expect`` are already ``js_json`` encoded."""

    id: str
    fn: str
    args: dict[str, Any]
    expect: Any = None
    raises: str | None = None
    message: str | None = None
    portable: bool = True
    note: str = ""

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {"id": self.id, "fn": self.fn, "args": self.args}
        if self.raises is None:
            out["expect"] = self.expect
        else:
            out["raises"] = self.raises
            out["message"] = self.message
        if not self.portable:
            out["portable"] = False
        if self.note:
            out["note"] = self.note
        return out


def run(
    case_id: str,
    fn_name: str,
    fn: Callable[..., Any],
    /,
    *,
    portable: bool = True,
    note: str = "",
    **args: Any,
) -> Case:
    """Call ``fn(**args)`` and record the outcome under ``fn_name``.

    The arguments are encoded before the call, so a function that mutates its input cannot
    change what the fixture says it was given. A non-portable case needs a ``note`` saying why.
    """
    if not portable and not note:
        raise ValueError(f"{case_id}: a non-portable case needs a note")
    encoded = {key: encode(value) for key, value in args.items()}
    try:
        value = fn(**args)
    except Exception as exc:
        return Case(
            case_id,
            fn_name,
            encoded,
            raises=type(exc).__name__,
            message=str(exc),
            portable=portable,
            note=note,
        )
    return Case(case_id, fn_name, encoded, expect=encode(value), portable=portable, note=note)


@dataclass(frozen=True)
class Family:
    """One fixture file.

    Attributes:
        name: The file stem under ``conformance/fixtures/``.
        functions: Each ``fn`` a case may name, with what it is in the Python SDK.
        messages: ``"exact"`` when the TypeScript SDK must raise the same message text,
            ``"reference"`` when the text is exported only to explain the case.
        ordered: Whether object key order in ``expect`` is part of the contract.
        build: Produces the cases by calling the real SDK.
    """

    name: str
    functions: dict[str, str]
    messages: str
    ordered: bool
    build: Callable[[], list[Case]]


FAMILIES: dict[str, Family] = {}


def family(
    name: str, *, functions: dict[str, str], messages: str = "reference", ordered: bool = False
) -> Callable[[Callable[[], list[Case]]], Callable[[], list[Case]]]:
    """Register the decorated function as the builder of family ``name``."""

    def register(build: Callable[[], list[Case]]) -> Callable[[], list[Case]]:
        if name in FAMILIES:
            raise ValueError(f"family {name!r} is registered twice")
        FAMILIES[name] = Family(name, functions, messages, ordered, build)
        return build

    return register


@contextmanager
def environ(values: dict[str, str | None]) -> Iterator[None]:
    """Run a block with these environment variables set (``None``: unset), then restore them."""
    env = {key: value for key, value in os.environ.items() if key not in values}
    env.update({key: value for key, value in values.items() if value is not None})
    with mock.patch.dict(os.environ, env, clear=True):
        yield


def dump(document: Any) -> str:
    """The exact text of an exported file: ASCII, two-space indent, one trailing newline."""
    return json.dumps(document, ensure_ascii=True, indent=2) + "\n"


def render(fam: Family) -> str:
    """Build ``fam``'s cases and return the text of its fixture file."""
    cases = fam.build()
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            raise ValueError(f"{fam.name}: case id {case.id!r} is used twice")
        seen.add(case.id)
        if case.fn not in fam.functions:
            raise ValueError(f"{fam.name}: case {case.id!r} names unknown fn {case.fn!r}")
    return dump(
        {
            "family": fam.name,
            "sdk_version": evalshift.__version__,
            "encoding": ENCODING,
            "messages": fam.messages,
            "ordered": fam.ordered,
            "functions": fam.functions,
            "cases": [case.to_json() for case in cases],
        }
    )


__all__ = [
    "ENCODING",
    "FAMILIES",
    "OUT_DIR",
    "REPO_ROOT",
    "Case",
    "Family",
    "dump",
    "environ",
    "family",
    "render",
    "run",
]
