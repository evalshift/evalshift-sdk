"""The TypeScript conformance export: the committed files are fresh and well formed.

``conformance/`` is generated from the real SDK by ``python -m tests.conformance.export``. The
TypeScript SDK vendors it, so a change to behaviour here that is not re-exported would leave
the two SDKs disagreeing with nothing to show it. ``test_committed_export_is_fresh`` is that
check; the rest pin the exporter's own pieces.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.conformance.export import build_all, stale
from tests.conformance.export.core import FAMILIES, OUT_DIR
from tests.conformance.export.js_json import MAX_SAFE_INTEGER, Opaque, encode
from tests.conformance.export.pytests import python_tests

EXPECTED_FAMILIES: set[str] = {
    "canonical_json",
    "conversation_dirs",
    "env",
    "fingerprints",
    "gc",
    "generation_config",
    "normalize_tools",
    "redaction",
    "requested_tool_calls",
    "sampling",
    "serialize",
    "store_uri",
    "suite_segments",
    "timestamps",
}


def test_committed_export_is_fresh() -> None:
    assert stale() == [], "run: uv run python -m tests.conformance.export"


def test_export_is_deterministic() -> None:
    assert build_all() == build_all()


def test_every_family_is_exported() -> None:
    assert set(FAMILIES) == EXPECTED_FAMILIES
    manifest = json.loads((OUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["families"]) == EXPECTED_FAMILIES


def test_exported_files_are_ascii_and_end_with_one_newline() -> None:
    for rel, text in build_all().items():
        assert text.isascii(), rel
        assert text.endswith("}\n") and not text.endswith("\n\n"), rel


def _cases() -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    for rel, text in build_all().items():
        if rel.startswith("fixtures/"):
            out.extend((rel, case) for case in json.loads(text)["cases"])
    return out


def test_every_case_has_one_outcome_and_a_non_portable_one_says_why() -> None:
    for rel, case in _cases():
        assert ("expect" in case) != ("raises" in case), (rel, case["id"])
        if case.get("portable") is False:
            assert case.get("note"), (rel, case["id"])


def test_no_fixture_covers_what_the_typescript_sdk_does_not_port() -> None:
    for rel, text in build_all().items():
        assert "EVALSHIFT_SINK" not in text, rel


@pytest.mark.parametrize(
    ("value", "encoded"),
    [
        (None, None),
        (True, True),
        ("text", "text"),
        (7, 7),
        (MAX_SAFE_INTEGER, MAX_SAFE_INTEGER),
        (MAX_SAFE_INTEGER + 1, {"$int": "9007199254740992"}),
        (-(MAX_SAFE_INTEGER + 1), {"$int": "-9007199254740992"}),
        (1.0, {"$float": "1.0"}),
        (1e-7, {"$float": "1e-07"}),
        (-0.0, {"$float": "-0.0"}),
        (float("inf"), {"$float": "inf"}),
        ([1, [2]], [1, [2]]),
        ((1, "a"), {"$tuple": [1, "a"]}),
        (b"\x00\xff", {"$bytes": "00ff"}),
        ({"b": 1, "a": 2}, {"b": 1, "a": 2}),
        ({"10": 1, "a": 2}, {"$dict": [["10", 1], ["a", 2]]}),
        ({"$float": 1}, {"$dict": [["$float", 1]]}),
        ({1: "a"}, {"$dict": [[1, "a"]]}),
        ({"a": {"0": (1.5,)}}, {"a": {"$dict": [["0", {"$tuple": [{"$float": "1.5"}]}]]}}),
        (Opaque("<object>"), {"$opaque": "<object>"}),
    ],
)
def test_js_json_encodes(value: Any, encoded: Any) -> None:
    assert encode(value) == encoded


def test_js_json_tags_nan() -> None:
    assert encode(float("nan")) == {"$float": "nan"}


def test_js_json_keeps_insertion_order() -> None:
    assert list(encode({"b": 1, "a": 2})) == ["b", "a"]


def test_js_json_refuses_what_typescript_cannot_build() -> None:
    with pytest.raises(TypeError, match="js_json cannot encode set"):
        encode({1, 2})


def test_python_test_list_reads_functions_and_test_classes(tmp_path: Path) -> None:
    tests = tmp_path / "tests"
    (tests / "adapters").mkdir(parents=True)
    (tests / "test_a.py").write_text(
        "def test_one(): ...\n"
        "async def test_two(): ...\n"
        "def helper(): ...\n"
        "class TestGroup:\n"
        "    def test_three(self): ...\n"
        "    def helper(self): ...\n"
        "class Helper:\n"
        "    def test_not_collected(self): ...\n",
        encoding="utf-8",
    )
    (tests / "adapters" / "test_b.py").write_text("def test_four(): ...\n", encoding="utf-8")
    (tests / "conftest.py").write_text("def test_not_a_test_file(): ...\n", encoding="utf-8")
    assert python_tests(tmp_path) == [
        "tests/adapters/test_b.py::test_four",
        "tests/test_a.py::TestGroup::test_three",
        "tests/test_a.py::test_one",
        "tests/test_a.py::test_two",
    ]


def test_python_test_list_leaves_out_the_exporter_tests() -> None:
    listed = json.loads((OUT_DIR / "python-tests.json").read_text(encoding="utf-8"))
    assert listed["count"] == len(listed["tests"])
    assert "tests/test_toolset.py::test_normalize_anthropic_shape" in listed["tests"]
    assert not [test for test in listed["tests"] if "test_ts_export.py" in test]
