"""Family ``requested_tool_calls``: what a model asked for, read from a provider response."""

from __future__ import annotations

from typing import Any

from evalshift.capture.api import _normalize_requested_tool_calls
from evalshift.capture.requested import extract_requested_tool_calls
from tests.conformance.export.core import Case, family, run


def _chat(message: Any) -> dict[str, Any]:
    return {"choices": [{"message": message}]}


def _tool_call(name: Any, arguments: Any, call_id: Any = "call_1") -> dict[str, Any]:
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


#: ``(case id, response)`` for ``extract_requested_tool_calls``.
_RESPONSES: list[tuple[str, Any]] = [
    ("chat_one_call", _chat({"tool_calls": [_tool_call("search", '{"q":"x"}')]})),
    (
        "chat_two_calls_in_order",
        _chat({"tool_calls": [_tool_call("b", "{}", "c2"), _tool_call("a", "{}", "c1")]}),
    ),
    ("chat_no_tool_calls", _chat({"content": "hi"})),
    ("chat_tool_calls_null", _chat({"content": "hi", "tool_calls": None})),
    ("chat_tool_calls_empty", _chat({"tool_calls": []})),
    ("chat_tool_calls_not_a_list", _chat({"tool_calls": {"0": 1}})),
    ("chat_arguments_empty_string", _chat({"tool_calls": [_tool_call("t", "")]})),
    ("chat_arguments_blank", _chat({"tool_calls": [_tool_call("t", "  \n")]})),
    ("chat_arguments_missing", _chat({"tool_calls": [{"id": "c", "function": {"name": "t"}}]})),
    ("chat_arguments_invalid_json", _chat({"tool_calls": [_tool_call("t", "{not json")]})),
    ("chat_arguments_json_array", _chat({"tool_calls": [_tool_call("t", "[1,2]")]})),
    ("chat_arguments_json_string", _chat({"tool_calls": [_tool_call("t", '"x"')]})),
    ("chat_arguments_already_an_object", _chat({"tool_calls": [_tool_call("t", {"q": "x"})]})),
    ("chat_arguments_duplicate_keys", _chat({"tool_calls": [_tool_call("t", '{"a":1,"a":2}')]})),
    (
        "chat_arguments_nested",
        _chat({"tool_calls": [_tool_call("t", '{"a":{"b":[1,null,true]}}')]}),
    ),
    (
        "chat_call_without_name_refuses_all",
        _chat({"tool_calls": [_tool_call("ok", "{}"), _tool_call("", "{}")]}),
    ),
    ("chat_call_name_not_a_string", _chat({"tool_calls": [_tool_call(5, "{}")]})),
    ("chat_call_without_function", _chat({"tool_calls": [{"id": "c"}]})),
    (
        "chat_call_id_missing",
        _chat({"tool_calls": [{"function": {"name": "t", "arguments": "{}"}}]}),
    ),
    ("chat_call_id_empty", _chat({"tool_calls": [_tool_call("t", "{}", "")]})),
    ("chat_call_id_number", _chat({"tool_calls": [_tool_call("t", "{}", 7)]})),
    ("chat_legacy_function_call", _chat({"function_call": {"name": "t", "arguments": '{"q":1}'}})),
    ("chat_legacy_function_call_without_name", _chat({"function_call": {"arguments": "{}"}})),
    ("chat_no_choices", {"choices": []}),
    (
        "chat_first_choice_only",
        {
            "choices": [
                {"message": {"tool_calls": [_tool_call("first", "{}")]}},
                {"message": {"tool_calls": [_tool_call("second", "{}")]}},
            ]
        },
    ),
    ("chat_first_choice_without_message", {"choices": [{}]}),
    ("chat_choices_not_a_list", {"choices": "x"}),
    (
        "responses_function_calls",
        {
            "output": [
                {"type": "reasoning", "id": "r1"},
                {
                    "type": "function_call",
                    "id": "fc_1",
                    "call_id": "call_9",
                    "name": "t",
                    "arguments": '{"q":"x"}',
                },
                {"type": "message", "content": []},
            ]
        },
    ),
    ("responses_no_function_calls", {"output": [{"type": "message", "content": []}]}),
    ("responses_empty_output", {"output": []}),
    (
        "responses_call_without_name",
        {"output": [{"type": "function_call", "call_id": "c", "arguments": "{}"}]},
    ),
    (
        "responses_item_id_is_not_the_call_id",
        {"output": [{"type": "function_call", "id": "fc_1", "name": "t", "arguments": "{}"}]},
    ),
    (
        "anthropic_tool_use",
        {
            "content": [
                {"type": "text", "text": "Let me look."},
                {"type": "tool_use", "id": "toolu_1", "name": "t", "input": {"q": "x"}},
            ]
        },
    ),
    ("anthropic_text_only", {"content": [{"type": "text", "text": "hi"}]}),
    ("anthropic_empty_content", {"content": []}),
    ("anthropic_content_is_a_string", {"content": "hi"}),
    ("anthropic_input_missing", {"content": [{"type": "tool_use", "id": "toolu_1", "name": "t"}]}),
    (
        "anthropic_input_not_an_object",
        {"content": [{"type": "tool_use", "id": "toolu_1", "name": "t", "input": [1]}]},
    ),
    (
        "anthropic_tool_use_without_name",
        {"content": [{"type": "tool_use", "id": "toolu_1", "input": {}}]},
    ),
    (
        "gemini_camel_case",
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "x"},
                            {"functionCall": {"name": "t", "args": {"q": "x"}}},
                        ]
                    }
                }
            ]
        },
    ),
    (
        "gemini_snake_case_with_id",
        {
            "candidates": [
                {"content": {"parts": [{"function_call": {"name": "t", "args": {}, "id": "g1"}}]}}
            ]
        },
    ),
    ("gemini_no_candidates", {"candidates": []}),
    (
        "gemini_first_candidate_only",
        {
            "candidates": [
                {"content": {"parts": []}},
                {"content": {"parts": [{"functionCall": {"name": "t"}}]}},
            ]
        },
    ),
    ("gemini_no_parts", {"candidates": [{"content": {}}]}),
    (
        "gemini_call_without_name",
        {"candidates": [{"content": {"parts": [{"functionCall": {"args": {}}}]}}]},
    ),
    (
        "gemini_args_not_an_object",
        {"candidates": [{"content": {"parts": [{"functionCall": {"name": "t", "args": "x"}}]}}]},
    ),
    ("unrecognised_object", {"foo": 1}),
    ("empty_object", {}),
    ("null", None),
    ("string", "choices"),
    ("list", [{"choices": []}]),
    ("number", 3),
]

#: ``(case id, value)`` for the ``requested_tool_calls=`` normaliser.
_VALUES: list[tuple[str, Any]] = [
    ("null_records_nothing", None),
    ("empty_list_is_a_value", []),
    ("exact_item", [{"name": "t", "arguments": {"q": "x"}, "call_id": "c1"}]),
    (
        "extra_keys_dropped",
        [{"name": "t", "arguments": {}, "call_id": "c1", "type": "function", "index": 0}],
    ),
    ("arguments_missing", [{"name": "t"}]),
    ("arguments_not_an_object", [{"name": "t", "arguments": '{"q":1}'}]),
    ("arguments_null", [{"name": "t", "arguments": None, "call_id": None}]),
    ("call_id_number_becomes_text", [{"name": "t", "call_id": 7}]),
    ("item_without_name_dropped", [{"name": "t"}, {"arguments": {}}]),
    ("item_name_empty_dropped", [{"name": ""}, {"name": "t"}]),
    ("item_not_an_object_dropped", ["t", {"name": "t"}]),
    ("nothing_readable_records_nothing", [{"arguments": {}}, 5]),
    ("not_a_list", {"name": "t"}),
    ("string", "t"),
    ("number", 1),
]


@family(
    "requested_tool_calls",
    functions={
        "extract_requested_tool_calls": (
            "evalshift.capture.requested.extract_requested_tool_calls(response): a list of "
            "{name, arguments, call_id} in response order, [] for a recognised response with "
            "no calls, null for anything else. Never raises."
        ),
        "normalize_requested_tool_calls": (
            "evalshift.capture.api._normalize_requested_tool_calls(value): what "
            "record_model_call(requested_tool_calls=value) stores; null means nothing is stored."
        ),
    },
    ordered=True,
)
def build() -> list[Case]:
    cases = [
        run(
            f"extract_{case_id}",
            "extract_requested_tool_calls",
            extract_requested_tool_calls,
            response=response,
        )
        for case_id, response in _RESPONSES
    ]
    cases.append(
        run(
            "extract_chat_arguments_nan",
            "extract_requested_tool_calls",
            extract_requested_tool_calls,
            response=_chat({"tool_calls": [_tool_call("t", '{"x": NaN}')]}),
            portable=False,
            note="Python's json.loads accepts NaN; JSON.parse does not, so TypeScript records {}.",
        )
    )
    cases.append(
        run(
            "extract_chat_arguments_big_integer",
            "extract_requested_tool_calls",
            extract_requested_tool_calls,
            response=_chat({"tool_calls": [_tool_call("t", '{"id": 12345678901234567890}')]}),
            portable=False,
            note="JSON.parse rounds an integer above 2**53 - 1; Python keeps it exact.",
        )
    )
    cases.extend(
        run(
            f"normalize_{case_id}",
            "normalize_requested_tool_calls",
            _normalize_requested_tool_calls,
            value=value,
        )
        for case_id, value in _VALUES
    )
    cases.append(
        run(
            "normalize_call_id_true_becomes_text",
            "normalize_requested_tool_calls",
            _normalize_requested_tool_calls,
            value=[{"name": "t", "call_id": True}],
            portable=False,
            note="str(True) is 'True' in Python; String(true) is 'true' in JavaScript.",
        )
    )
    cases.append(
        run(
            "normalize_tuple",
            "normalize_requested_tool_calls",
            _normalize_requested_tool_calls,
            value=({"name": "t"},),
            portable=False,
            note="JavaScript has no tuple.",
        )
    )
    return cases
