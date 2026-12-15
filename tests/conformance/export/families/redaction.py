"""Family ``redaction``: ``default_redactor``, the redacted fields and the ``redact=`` setting."""

from __future__ import annotations

from typing import Any

from evalshift.redaction import default_redactor, resolve_redactor
from evalshift.redaction.base import _REDACTABLE_FIELDS
from tests.conformance.export.core import Case, family, run

_KEY = "sk-abcdefghijklmnop"  # "sk-" + exactly 16 characters, the shortest key that is masked


def redactable_fields() -> dict[str, list[str]]:
    return {kind: list(fields) for kind, fields in _REDACTABLE_FIELDS.items()}


def resolve_redactor_kind(redact: Any) -> str:
    """Which redactor ``redact=`` selects: ``"default"`` or ``"none"``. Raises as the SDK does."""
    resolved = resolve_redactor(redact)
    if resolved is None:
        return "none"
    return "default" if resolved is default_redactor else "custom"


#: ``(case id, value)`` for ``default_redactor``.
_VALUES: list[tuple[str, Any]] = [
    ("plain_text", "nothing to see here"),
    ("empty_string", ""),
    ("email", "write to jane.doe+tag@example.co.uk today"),
    ("email_two", "a@b.co, c_d@e-f.org"),
    ("email_minimal", "a@b.c"),
    ("email_without_dot_is_not_one", "user@localhost"),
    ("email_trailing_dot_taken", "mail me at jane@example.com."),
    ("email_unicode_letters", "用户@例子.公司 and josé@café.fr"),
    ("email_at_only", "@"),
    ("bearer", "Authorization: Bearer abc.DEF-123_xyz"),
    ("bearer_lowercase_word_rewritten", "bearer abc123"),
    ("bearer_uppercase_and_tab", "BEARER\tabc123"),
    ("bearer_many_spaces_collapsed", "Bearer    abc123 rest"),
    ("bearer_without_token", "Bearer "),
    ("bearer_inside_a_word", "TheBearer abc123"),
    ("bearer_base64", "Bearer abc/def=="),
    ("bearer_delimiters", "Authorization: Bearer abc/def==, next (bearer +a~b._-9/=) tail"),
    ("openai_key", f"key={_KEY}"),
    ("openai_key_long", "sk-proj-AbC_123-xyzABCDEFGHIJKLMNOP"),
    ("openai_key_fifteen_characters_kept", "sk-abcdefghijklmno"),
    ("openai_key_inside_a_word_kept", f"ta{_KEY}"),
    ("openai_key_after_a_letter_with_accent_kept", f"é{_KEY}"),
    ("openai_key_after_punctuation", f"({_KEY})"),
    ("aws_key", "AKIAIOSFODNN7EXAMPLE"),
    ("aws_key_lowercase_kept", "akiaiosfodnn7example"),
    ("aws_key_seventeen_characters_kept", "AKIAIOSFODNN7EXAMPLEX"),
    ("aws_key_inside_a_word_kept", "XAKIAIOSFODNN7EXAMPLE"),
    ("bearer_before_key", f"Bearer {_KEY}"),
    (
        "everything_at_once",
        f"jane@example.com used {_KEY} and AKIAIOSFODNN7EXAMPLE with Bearer tok.en",
    ),
    ("already_masked", "[REDACTED_EMAIL] [REDACTED_KEY] Bearer [REDACTED_KEY]"),
    ("multiline", f"line one jane@example.com\nline two {_KEY}"),
    ("number", 42),
    ("true", True),
    ("null", None),
    ("list", ["jane@example.com", 1, None, ["nested@example.com"]]),
    ("object_values_only", {"jane@example.com": "jane@example.com", "n": 1}),
    ("object_nested", {"user": {"email": "jane@example.com", "tags": ["x", f"{_KEY}"]}}),
    ("empty_containers", {"a": [], "b": {}}),
]


#: Not ``True``, not ``False`` and not callable: each is refused, however truthy it looks.
_INVALID_SETTINGS: list[tuple[str, Any]] = [
    ("null", None),
    ("one", 1),
    ("zero", 0),
    ("string", "true"),
    ("object", {}),
]


@family(
    "redaction",
    functions={
        "default_redactor": (
            "evalshift.default_redactor(value): a masked copy; strings are masked, objects and "
            "arrays walked (values only, never keys), everything else returned as is."
        ),
        "redactable_fields": (
            "evalshift.redaction.base._REDACTABLE_FIELDS: per span kind, the span.data fields "
            "handed to the redactor."
        ),
        "resolve_redactor_kind": (
            "evalshift.redaction.resolve_redactor(redact): 'default' for true, 'none' for false, "
            "TypeError for anything that is neither a boolean nor a function."
        ),
    },
)
def build() -> list[Case]:
    cases = [run("redactable_fields", "redactable_fields", redactable_fields)]
    cases.extend(
        run(f"mask_{case_id}", "default_redactor", default_redactor, value=value)
        for case_id, value in _VALUES
    )
    cases.append(
        run(
            "mask_tuple",
            "default_redactor",
            default_redactor,
            value=("jane@example.com", 1),
            portable=False,
            note="JavaScript has no tuple.",
        )
    )
    for case_id, setting in [("true", True), ("false", False)]:
        cases.append(
            run(
                f"setting_{case_id}", "resolve_redactor_kind", resolve_redactor_kind, redact=setting
            )
        )
    for case_id, invalid in _INVALID_SETTINGS:
        cases.append(
            run(
                f"setting_{case_id}", "resolve_redactor_kind", resolve_redactor_kind, redact=invalid
            )
        )
    return cases
