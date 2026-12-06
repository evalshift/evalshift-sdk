"""Family ``generation_config``: the allow-list applied to a model call's settings."""

from __future__ import annotations

from typing import Any

from evalshift.capture.generation import GENERATION_KEYS, sanitize_generation_config
from tests.conformance.export.core import Case, family, run
from tests.conformance.export.js_json import Opaque


def generation_keys() -> list[str]:
    return list(GENERATION_KEYS)


#: ``(case id, config)``.
_CONFIGS: list[tuple[str, Any]] = [
    ("every_allowed_key", {key: index for index, key in enumerate(GENERATION_KEYS, start=1)}),
    ("output_follows_the_allow_list_order", {"max_tokens": 100, "top_p": 1, "temperature": 0}),
    (
        "unknown_keys_dropped",
        {"temperature": 1, "system_instruction": "secret", "safety_settings": []},
    ),
    ("only_unknown_keys", {"system_instruction": "secret"}),
    ("empty", {}),
    ("null_values_dropped", {"temperature": None, "max_tokens": 5}),
    ("only_null_values", {"temperature": None}),
    ("false_kept", {"parallel_tool_calls": False}),
    ("zero_kept", {"temperature": 0, "max_tokens": 0}),
    ("empty_string_kept", {"response_mime_type": ""}),
    ("empty_containers_kept", {"response_schema": {}, "tool_choice": []}),
    (
        "nested_object_kept",
        {"response_format": {"type": "json_schema", "json_schema": {"name": "x", "strict": True}}},
    ),
    ("nested_list_kept", {"tool_choice": [{"type": "function", "name": "t"}, None, 1, "x"]}),
    ("tool_choice_string", {"tool_choice": "auto"}),
    ("fractional_values", {"temperature": 0.7, "top_p": 0.95}),
    ("not_an_object_list", [["temperature", 1]]),
    ("not_an_object_string", "temperature"),
    ("not_an_object_null", None),
    ("not_an_object_number", 5),
]


@family(
    "generation_config",
    functions={
        "generation_keys": (
            "list(evalshift.capture.generation.GENERATION_KEYS): the allow-list, in order."
        ),
        "sanitize_generation_config": (
            "evalshift.capture.generation.sanitize_generation_config(config): the allow-listed, "
            "non-null entries in GENERATION_KEYS order, or null when none is left. Never raises."
        ),
    },
    ordered=True,
)
def build() -> list[Case]:
    cases = [run("generation_keys", "generation_keys", generation_keys)]
    cases.extend(
        run(case_id, "sanitize_generation_config", sanitize_generation_config, config=config)
        for case_id, config in _CONFIGS
    )
    cases.append(
        run(
            "object_value_becomes_its_text",
            "sanitize_generation_config",
            sanitize_generation_config,
            config={"response_schema": Opaque("<class 'app.Answer'>")},
            portable=False,
            note=(
                "Python falls back to str(value). TypeScript defines its own text for a value "
                "JSON cannot hold."
            ),
        )
    )
    cases.append(
        run(
            "tuple_becomes_a_list",
            "sanitize_generation_config",
            sanitize_generation_config,
            config={"tool_choice": ("a", "b")},
            portable=False,
            note="JavaScript has no tuple.",
        )
    )
    return cases
