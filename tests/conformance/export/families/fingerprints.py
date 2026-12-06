"""Family ``fingerprints``: the content address of a normalised toolset."""

from __future__ import annotations

import json

from evalshift.capture.toolset import fingerprint_tools
from tests.conformance.export.core import Case, family, run

#: The two fingerprints pinned in ``tests/test_toolset.py`` and in the CLI's own tests.
THREE_TOOL_FINGERPRINT = "sha256:8128183b3b2871d3887b7a21b3ac2e1928d939180e9ea12ec583e93bb1ccebde"
EMPTY_TOOLSET_FINGERPRINT = (
    "sha256:4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
)

_SCHEDULE = (
    '{"name":"get_schedule","description":"Look up a user\'s schedule for a given date.",'
    '"input_schema":{"type":"object","properties":{"date":{"type":"string"}},"required":["date"]}}'
)
_TASK = (
    '{"name":"add_task","description":"Add a task to the user\'s to-do list.",'
    '"input_schema":{"type":"object","properties":{"title":{"type":"string"}},"required":["title"]}}'
)
_EMAIL = (
    '{"name":"send_email","description":"Send an email to a recipient.",'
    '"input_schema":{"type":"object","properties":{"to":{"type":"string"},'
    '"body":{"type":"string"}},"required":["to","body"]}}'
)


def fingerprint_tools_text(tools_json: str) -> str:
    """``fingerprint_tools(json.loads(tools_json))``: the tools as their sidecar would hold them."""
    return fingerprint_tools(json.loads(tools_json))


#: ``(case id, JSON text of an already-normalised tool list)``.
_TOOLSETS: list[tuple[str, str]] = [
    ("empty", "[]"),
    ("three_tools", f"[{_SCHEDULE},{_TASK},{_EMAIL}]"),
    ("three_tools_other_order", f"[{_EMAIL},{_SCHEDULE},{_TASK}]"),
    ("one_tool", f"[{_TASK}]"),
    ("strict_true", '[{"name":"t","description":"","input_schema":{},"strict":true}]'),
    ("strict_absent", '[{"name":"t","description":"","input_schema":{}}]'),
    (
        "schema_key_order_irrelevant",
        '[{"input_schema":{"b":1,"a":2},"description":"d","name":"t"}]',
    ),
    (
        "schema_key_order_irrelevant_twin",
        '[{"name":"t","description":"d","input_schema":{"a":2,"b":1}}]',
    ),
    (
        "schema_numbers",
        '[{"name":"t","description":"","input_schema":{"minimum":0.5,"multipleOf":1e-7,"maximum":1e+21,"default":1}}]',
    ),
    (
        "unicode_description",
        '[{"name":"t","description":"Prüfe 日程 \U0001f4c5","input_schema":{}}]',
    ),
    (
        "names_sorted_by_code_point",
        '[{"name":"b","description":"","input_schema":{}},{"name":"B","description":"","input_schema":{}},{"name":"a","description":"","input_schema":{}}]',
    ),
    (
        "names_astral_after_bmp",
        '[{"name":"\U0001f600","description":"","input_schema":{}},{"name":"￿","description":"","input_schema":{}}]',
    ),
    (
        "same_name_keeps_input_order",
        '[{"name":"t","description":"second","input_schema":{}},{"name":"t","description":"first","input_schema":{}}]',
    ),
    (
        "same_name_keeps_input_order_twin",
        '[{"name":"t","description":"first","input_schema":{}},{"name":"t","description":"second","input_schema":{}}]',
    ),
    ("tool_without_name", '[{"description":"","input_schema":{}}]'),
]


@family(
    "fingerprints",
    functions={
        "fingerprint_tools_text": (
            "evalshift.capture.toolset.fingerprint_tools(json.loads(tools_json)): sort by name "
            "(stable), canonical JSON, SHA-256, 'sha256:' prefix. TypeScript: "
            "fingerprintTools(JSON.parse(tools_json))."
        ),
    },
)
def build() -> list[Case]:
    cases = [
        run(case_id, "fingerprint_tools_text", fingerprint_tools_text, tools_json=text)
        for case_id, text in _TOOLSETS
    ]
    pinned = {"empty": EMPTY_TOOLSET_FINGERPRINT, "three_tools": THREE_TOOL_FINGERPRINT}
    for case in cases:
        if case.id in pinned and case.expect != pinned[case.id]:
            raise AssertionError(f"fingerprints: {case.id} no longer matches the pinned hash")
    return cases
