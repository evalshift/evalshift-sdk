"""Family ``normalize_tools``: reducing a provider's tool list to the canonical shape."""

from __future__ import annotations

from typing import Any

from evalshift.capture.toolset import normalize_tools
from tests.conformance.export.core import Case, family, run

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"date": {"type": "string"}},
    "required": ["date"],
}
_ANTHROPIC: dict[str, Any] = {
    "name": "get_schedule",
    "description": "Look up.",
    "input_schema": _SCHEMA,
}
_OPENAI: dict[str, Any] = {
    "type": "function",
    "function": {"name": "add_task", "description": "Add a task.", "parameters": _SCHEMA},
}

#: ``(case id, raw value)``: every one of these behaves the same in JavaScript.
_PORTABLE: list[tuple[str, Any]] = [
    ("anthropic_tool", _ANTHROPIC),
    ("openai_tool", _OPENAI),
    ("list_mixing_shapes", [_ANTHROPIC, _OPENAI]),
    ("empty_list_is_a_toolset", []),
    ("anthropic_extra_keys_dropped", {**_ANTHROPIC, "cache_control": {"type": "ephemeral"}}),
    ("openai_extra_keys_dropped", {**_OPENAI, "function": {**_OPENAI["function"], "x": 1}}),
    ("description_missing", {"name": "t", "input_schema": {}}),
    ("description_null", {"name": "t", "description": None, "input_schema": {}}),
    ("description_empty", {"name": "t", "description": "", "input_schema": {}}),
    ("schema_missing", {"name": "t", "description": "d"}),
    ("schema_null", {"name": "t", "description": "d", "input_schema": None}),
    ("schema_empty_list_kept", {"name": "t", "input_schema": []}),
    ("schema_false_kept", {"name": "t", "input_schema": False}),
    ("schema_zero_kept", {"name": "t", "input_schema": 0}),
    ("schema_empty_string_kept", {"name": "t", "input_schema": ""}),
    ("schema_string_kept", {"name": "t", "input_schema": "not a schema"}),
    ("openai_parameters_missing", {"type": "function", "function": {"name": "t"}}),
    ("strict_true_anthropic", {"name": "t", "input_schema": {}, "strict": True}),
    ("strict_true_openai", {"type": "function", "function": {"name": "t", "strict": True}}),
    ("strict_truthy_number", {"name": "t", "input_schema": {}, "strict": 1}),
    ("strict_truthy_string", {"name": "t", "input_schema": {}, "strict": "yes"}),
    ("strict_false_omitted", {"name": "t", "input_schema": {}, "strict": False}),
    ("strict_zero_omitted", {"name": "t", "input_schema": {}, "strict": 0}),
    ("strict_empty_string_omitted", {"name": "t", "input_schema": {}, "strict": ""}),
    ("strict_null_omitted", {"name": "t", "input_schema": {}, "strict": None}),
    (
        "strict_outside_function_ignored",
        {"type": "function", "strict": True, "function": {"name": "t"}},
    ),
    ("name_empty", {"name": "", "input_schema": {}}),
    ("name_not_a_string", {"name": 7, "input_schema": {}}),
    ("name_missing", {"description": "d", "input_schema": {}}),
    ("openai_name_empty", {"type": "function", "function": {"name": ""}}),
    (
        "openai_function_not_an_object_falls_back_to_name",
        {"type": "function", "function": "x", "name": "t"},
    ),
    (
        "openai_type_other_falls_back_to_name",
        {"type": "custom", "function": {"name": "f"}, "name": "t"},
    ),
    ("one_bad_item_rejects_the_list", [_ANTHROPIC, {"nope": 1}]),
    ("list_of_non_tools", [1, 2]),
    ("nested_list_rejected", [[_ANTHROPIC]]),
    ("empty_object", {}),
    ("null", None),
    ("number", 42),
    ("true", True),
    ("empty_string_is_not_a_list", ""),
    ("string_is_not_a_list", "get_schedule"),
]


@family(
    "normalize_tools",
    functions={
        "normalize_tools": (
            "evalshift.capture.toolset.normalize_tools(raw): a list of {name, description, "
            "input_schema[, strict: true]} or null. Never raises."
        ),
    },
    ordered=True,
)
def build() -> list[Case]:
    cases = [
        run(case_id, "normalize_tools", normalize_tools, raw=raw) for case_id, raw in _PORTABLE
    ]
    cases.append(
        run(
            "tuple_of_tools",
            "normalize_tools",
            normalize_tools,
            raw=(_ANTHROPIC, _OPENAI),
            portable=False,
            note="JavaScript has no tuple; an array is the only sequence.",
        )
    )
    cases.append(
        run(
            "gemini_declarations_as_a_plain_object",
            "normalize_tools",
            normalize_tools,
            raw={"function_declarations": [{"name": "t", "description": "d", "parameters": {}}]},
            portable=False,
            note=(
                "Python reads Gemini's function_declarations by attribute, so a dict with that "
                "key is not a tool. A Gemini tool in JavaScript is a plain object, so the "
                "TypeScript SDK accepts functionDeclarations and function_declarations keys."
            ),
        )
    )
    return cases
